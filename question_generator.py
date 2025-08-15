#!/usr/bin/env python3
"""
Question Generator for RAG Pipeline Testing
Uses NVIDIA Curator to generate questions from Common Crawl PDF data
"""

import os
import json
import asyncio
import logging
from pathlib import Path
from typing import List, Dict, Any
from dotenv import load_dotenv
import openai
from tqdm import tqdm
import jsonlines
from concurrent.futures import ThreadPoolExecutor
import time

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class QuestionGenerator:
    def __init__(self):
        self.openai_client = openai.OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")
        )
        self.model_name = os.getenv("CURATOR_MODEL_NAME", "gpt-4")
        self.max_questions = int(os.getenv("CURATOR_MAX_QUESTIONS", "1000"))
        self.batch_size = int(os.getenv("CURATOR_BATCH_SIZE", "10"))
        
        # Directories
        self.common_crawl_dir = Path(os.getenv("COMMON_CRAWL_DATA_DIR", "./common_crawl_data"))
        self.pdf_extract_dir = Path(os.getenv("PDF_EXTRACT_DIR", "./extracted_pdfs"))
        self.output_dir = Path("./generated_questions")
        self.output_dir.mkdir(exist_ok=True)
        
    def extract_text_from_pdf(self, pdf_path: Path) -> str:
        """Extract text content from PDF file"""
        try:
            import PyPDF2
            with open(pdf_path, 'rb') as file:
                pdf_reader = PyPDF2.PdfReader(file)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
                return text.strip()
        except Exception as e:
            logger.warning(f"Failed to extract text from {pdf_path}: {e}")
            return ""
    
    def chunk_text(self, text: str, chunk_size: int = 2000) -> List[str]:
        """Split text into chunks for processing"""
        words = text.split()
        chunks = []
        current_chunk = []
        current_size = 0
        
        for word in words:
            if current_size + len(word) + 1 > chunk_size:
                chunks.append(" ".join(current_chunk))
                current_chunk = [word]
                current_size = len(word)
            else:
                current_chunk.append(word)
                current_size += len(word) + 1
        
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks
    
    async def generate_questions_for_chunk(self, chunk: str, chunk_id: int) -> List[Dict[str, Any]]:
        """Generate questions for a text chunk using Curator-inspired approach"""
        
        # Curator-inspired prompt for question generation
        system_prompt = """You are an expert at generating diverse, realistic questions that users might ask about the given content. 
        Generate questions that:
        1. Are specific to the content provided
        2. Cover different types of queries (factual, analytical, comparative)
        3. Vary in complexity and detail
        4. Would be realistic for a RAG system to answer
        5. Include follow-up questions that might be asked in a conversation
        
        For each question, provide:
        - The question text
        - Expected answer type (factual, analytical, comparative, etc.)
        - Difficulty level (easy, medium, hard)
        - Context needed for the question
        """
        
        user_prompt = f"""Based on the following content, generate 3-5 diverse questions that users might ask:

Content:
{chunk[:1500]}...

Generate questions in JSON format:
{{
    "questions": [
        {{
            "question": "What is...",
            "answer_type": "factual",
            "difficulty": "easy",
            "context": "brief description of what this question is about"
        }}
    ]
}}"""

        try:
            response = await asyncio.to_thread(
                self.openai_client.chat.completions.create,
                model=self.model_name,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
                max_tokens=1000
            )
            
            # Parse the response
            content = response.choices[0].message.content
            try:
                # Try to extract JSON from the response
                if "```json" in content:
                    json_start = content.find("```json") + 7
                    json_end = content.find("```", json_start)
                    json_str = content[json_start:json_end].strip()
                else:
                    json_str = content.strip()
                
                result = json.loads(json_str)
                questions = result.get("questions", [])
                
                # Add metadata
                for question in questions:
                    question["chunk_id"] = chunk_id
                    question["source_chunk"] = chunk[:200] + "..." if len(chunk) > 200 else chunk
                    question["generated_at"] = time.time()
                
                return questions
                
            except json.JSONDecodeError:
                logger.warning(f"Failed to parse JSON response for chunk {chunk_id}")
                return []
                
        except Exception as e:
            logger.error(f"Error generating questions for chunk {chunk_id}: {e}")
            return []
    
    async def process_pdf_files(self) -> List[Dict[str, Any]]:
        """Process all PDF files and generate questions"""
        all_questions = []
        
        # Find all PDF files
        pdf_files = list(self.pdf_extract_dir.glob("**/*.pdf"))
        logger.info(f"Found {len(pdf_files)} PDF files to process")
        
        for pdf_file in tqdm(pdf_files, desc="Processing PDF files"):
            # Extract text from PDF
            text = self.extract_text_from_pdf(pdf_file)
            if not text:
                continue
            
            # Chunk the text
            chunks = self.chunk_text(text)
            logger.info(f"Generated {len(chunks)} chunks from {pdf_file.name}")
            
            # Generate questions for each chunk
            for i, chunk in enumerate(chunks):
                if len(all_questions) >= self.max_questions:
                    break
                    
                questions = await self.generate_questions_for_chunk(chunk, f"{pdf_file.stem}_{i}")
                all_questions.extend(questions)
                
                # Add delay to respect rate limits
                await asyncio.sleep(1)
        
        return all_questions[:self.max_questions]
    
    def save_questions(self, questions: List[Dict[str, Any]], filename: str = "generated_questions.json"):
        """Save generated questions to file"""
        output_path = self.output_dir / filename
        
        with open(output_path, 'w') as f:
            json.dump({
                "metadata": {
                    "total_questions": len(questions),
                    "generated_at": time.time(),
                    "model_used": self.model_name
                },
                "questions": questions
            }, f, indent=2)
        
        logger.info(f"Saved {len(questions)} questions to {output_path}")
        return output_path
    
    def create_genai_perf_payload(self, questions: List[Dict[str, Any]]) -> str:
        """Create a payload file compatible with GenAI-Perf"""
        payload_path = self.output_dir / "genai_perf_payload.json"
        
        # Format for GenAI-Perf input file
        payload_data = []
        for i, question_data in enumerate(questions):
            payload_data.append({
                "id": i,
                "input": {
                    "messages": [
                        {
                            "role": "user",
                            "content": question_data["question"]
                        }
                    ]
                },
                "expected_output": {
                    "answer_type": question_data.get("answer_type", "factual"),
                    "difficulty": question_data.get("difficulty", "medium")
                }
            })
        
        with open(payload_path, 'w') as f:
            json.dump(payload_data, f, indent=2)
        
        logger.info(f"Created GenAI-Perf payload file: {payload_path}")
        return payload_path

async def main():
    """Main function to run the question generation process"""
    generator = QuestionGenerator()
    
    logger.info("Starting question generation process...")
    
    # Process PDF files and generate questions
    questions = await generator.process_pdf_files()
    
    if not questions:
        logger.error("No questions were generated!")
        return
    
    # Save questions in various formats
    generator.save_questions(questions, "curator_questions.json")
    generator.create_genai_perf_payload(questions)
    
    # Also save as JSONL for easier processing
    jsonl_path = generator.output_dir / "questions.jsonl"
    with jsonlines.open(jsonl_path, 'w') as writer:
        for question in questions:
            writer.write(question)
    
    logger.info(f"Question generation complete! Generated {len(questions)} questions.")
    logger.info(f"Files saved in: {generator.output_dir}")

if __name__ == "__main__":
    asyncio.run(main())
