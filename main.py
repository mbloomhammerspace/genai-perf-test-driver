#!/usr/bin/env python3
"""
Main Orchestration Script for RAG Pipeline Performance Testing
Combines Curator question generation with GenAI-Perf performance testing
"""

import os
import sys
import asyncio
import logging
import argparse
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv

# Import our modules
from question_generator import QuestionGenerator
from genai_perf_runner import GenAIPerfRunner

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('rag_performance_test.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

class RAGPerformanceTestOrchestrator:
    def __init__(self):
        self.question_generator = QuestionGenerator()
        self.genai_perf_runner = GenAIPerfRunner()
        
        # Check required environment variables
        self._validate_environment()
    
    def _validate_environment(self):
        """Validate that required environment variables are set"""
        required_vars = ["OPENAI_API_KEY"]
        missing_vars = []
        
        for var in required_vars:
            if not os.getenv(var):
                missing_vars.append(var)
        
        if missing_vars:
            logger.error(f"Missing required environment variables: {missing_vars}")
            logger.error("Please set these variables in your .env file")
            sys.exit(1)
        
        logger.info("Environment validation passed")
    
    async def generate_questions(self, force_regenerate: bool = False) -> Optional[Path]:
        """Generate questions using Curator approach"""
        questions_file = self.question_generator.output_dir / "curator_questions.json"
        
        if questions_file.exists() and not force_regenerate:
            logger.info(f"Questions file already exists: {questions_file}")
            return questions_file
        
        logger.info("Starting question generation process...")
        
        try:
            # Check if PDF files exist
            pdf_files = list(self.question_generator.pdf_extract_dir.glob("**/*.pdf"))
            if not pdf_files:
                logger.error(f"No PDF files found in {self.question_generator.pdf_extract_dir}")
                logger.error("Please ensure you have PDF files in the extracted_pdfs directory")
                return None
            
            logger.info(f"Found {len(pdf_files)} PDF files to process")
            
            # Generate questions
            questions = await self.question_generator.process_pdf_files()
            
            if not questions:
                logger.error("No questions were generated!")
                return None
            
            # Save questions
            self.question_generator.save_questions(questions, "curator_questions.json")
            self.question_generator.create_genai_perf_payload(questions)
            
            logger.info(f"Successfully generated {len(questions)} questions")
            return questions_file
            
        except Exception as e:
            logger.error(f"Error during question generation: {e}")
            return None
    
    def run_performance_test(self, questions_file: Path, generate_report: bool = True) -> bool:
        """Run the performance test using GenAI-Perf"""
        logger.info("Starting performance test...")
        
        try:
            success = self.genai_perf_runner.run_performance_test(questions_file)
            
            if success and generate_report:
                self.genai_perf_runner.generate_report()
                logger.info("Performance report generated")
            
            return success
            
        except Exception as e:
            logger.error(f"Error during performance test: {e}")
            return False
    
    def check_prerequisites(self) -> bool:
        """Check if all prerequisites are met"""
        logger.info("Checking prerequisites...")
        
        # Check if genai-perf is installed
        try:
            import subprocess
            result = subprocess.run(["genai-perf", "--version"], 
                                  capture_output=True, text=True)
            if result.returncode != 0:
                logger.error("genai-perf is not installed or not in PATH")
                logger.error("Please install genai-perf: pip install genai-perf")
                return False
            logger.info("✓ genai-perf is available")
        except Exception as e:
            logger.error(f"Error checking genai-perf: {e}")
            return False
        
        # Check if required directories exist
        required_dirs = [
            self.question_generator.pdf_extract_dir,
            self.question_generator.output_dir,
            self.genai_perf_runner.results_dir
        ]
        
        for dir_path in required_dirs:
            dir_path.mkdir(exist_ok=True)
            logger.info(f"✓ Directory ready: {dir_path}")
        
        # Check if PDF files exist
        pdf_files = list(self.question_generator.pdf_extract_dir.glob("**/*.pdf"))
        if not pdf_files:
            logger.warning(f"No PDF files found in {self.question_generator.pdf_extract_dir}")
            logger.warning("You may need to extract PDFs from Common Crawl data first")
        else:
            logger.info(f"✓ Found {len(pdf_files)} PDF files")
        
        return True
    
    async def run_complete_workflow(self, 
                                  force_regenerate_questions: bool = False,
                                  generate_report: bool = True) -> bool:
        """Run the complete workflow from question generation to performance testing"""
        
        logger.info("=" * 60)
        logger.info("RAG Pipeline Performance Test Workflow")
        logger.info("=" * 60)
        
        # Check prerequisites
        if not self.check_prerequisites():
            logger.error("Prerequisites check failed")
            return False
        
        # Step 1: Generate questions
        logger.info("\nStep 1: Generating questions from PDF data...")
        questions_file = await self.generate_questions(force_regenerate_questions)
        
        if not questions_file:
            logger.error("Question generation failed")
            return False
        
        # Step 2: Run performance test
        logger.info("\nStep 2: Running performance test...")
        success = self.run_performance_test(questions_file, generate_report)
        
        if success:
            logger.info("\n" + "=" * 60)
            logger.info("Workflow completed successfully!")
            logger.info(f"Results saved in: {self.genai_perf_runner.results_dir}")
            logger.info("=" * 60)
        else:
            logger.error("\nWorkflow failed during performance testing")
        
        return success

def main():
    parser = argparse.ArgumentParser(
        description="RAG Pipeline Performance Testing with Curator and GenAI-Perf"
    )
    parser.add_argument(
        "--force-regenerate", 
        action="store_true",
        help="Force regeneration of questions even if they exist"
    )
    parser.add_argument(
        "--skip-report", 
        action="store_true",
        help="Skip generation of performance report"
    )
    parser.add_argument(
        "--questions-only", 
        action="store_true",
        help="Only generate questions, skip performance testing"
    )
    parser.add_argument(
        "--performance-only", 
        action="store_true",
        help="Only run performance testing, skip question generation"
    )
    parser.add_argument(
        "--questions-file", 
        type=str,
        help="Path to existing questions file for performance testing"
    )
    
    args = parser.parse_args()
    
    orchestrator = RAGPerformanceTestOrchestrator()
    
    if args.questions_only:
        # Only generate questions
        logger.info("Running question generation only...")
        asyncio.run(orchestrator.generate_questions(args.force_regenerate))
        
    elif args.performance_only:
        # Only run performance test
        if args.questions_file:
            questions_file = Path(args.questions_file)
        else:
            questions_file = orchestrator.question_generator.output_dir / "curator_questions.json"
        
        if not questions_file.exists():
            logger.error(f"Questions file not found: {questions_file}")
            sys.exit(1)
        
        logger.info("Running performance test only...")
        orchestrator.run_performance_test(questions_file, not args.skip_report)
        
    else:
        # Run complete workflow
        asyncio.run(orchestrator.run_complete_workflow(
            force_regenerate_questions=args.force_regenerate,
            generate_report=not args.skip_report
        ))

if __name__ == "__main__":
    main()
