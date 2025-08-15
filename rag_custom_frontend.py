#!/usr/bin/env python3
"""
Custom Frontend for GenAI-Perf RAG Pipeline Testing
Handles RAG-specific requests and integrates with chain server
"""

import os
import json
import asyncio
import aiohttp
import logging
from typing import Dict, Any, List, Optional
from dotenv import load_dotenv
import time

# Load environment variables
load_dotenv()

logger = logging.getLogger(__name__)

class RAGCustomFrontend:
    def __init__(self):
        self.rag_endpoint = os.getenv("RAG_ENDPOINT_URL", "http://localhost:8000")
        self.chain_server_url = os.getenv("CHAIN_SERVER_URL", "http://localhost:8001")
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        
        # Session for HTTP requests
        self.session = None
        
    async def __aenter__(self):
        """Async context manager entry"""
        self.session = aiohttp.ClientSession(
            headers={
                "Authorization": f"Bearer {self.openai_api_key}",
                "Content-Type": "application/json"
            },
            timeout=aiohttp.ClientTimeout(total=30)
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit"""
        if self.session:
            await self.session.close()
    
    async def health_check(self) -> bool:
        """Check if the RAG pipeline is healthy"""
        try:
            # Check chain server health
            async with self.session.get(f"{self.chain_server_url}/health") as response:
                if response.status == 200:
                    logger.info("Chain server is healthy")
                    return True
                else:
                    logger.warning(f"Chain server health check failed: {response.status}")
                    return False
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return False
    
    async def query_rag_pipeline(self, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """Query the RAG pipeline"""
        try:
            # Prepare the request payload
            payload = {
                "query": query,
                "context": context or {},
                "stream": True,
                "max_tokens": 1000,
                "temperature": 0.7
            }
            
            # Try chain server first
            try:
                async with self.session.post(
                    f"{self.chain_server_url}/v1/rag/query",
                    json=payload
                ) as response:
                    if response.status == 200:
                        result = await response.json()
                        return {
                            "success": True,
                            "response": result.get("answer", ""),
                            "sources": result.get("sources", []),
                            "metadata": result.get("metadata", {})
                        }
            except Exception as e:
                logger.warning(f"Chain server query failed, trying direct RAG endpoint: {e}")
            
            # Fallback to direct RAG endpoint
            async with self.session.post(
                f"{self.rag_endpoint}/v1/chat/completions",
                json={
                    "model": "gpt-4",
                    "messages": [{"role": "user", "content": query}],
                    "stream": True,
                    "max_tokens": 1000,
                    "temperature": 0.7
                }
            ) as response:
                if response.status == 200:
                    # Handle streaming response
                    full_response = ""
                    async for line in response.content:
                        line = line.decode('utf-8').strip()
                        if line.startswith('data: '):
                            data = line[6:]
                            if data == '[DONE]':
                                break
                            try:
                                chunk = json.loads(data)
                                if 'choices' in chunk and chunk['choices']:
                                    delta = chunk['choices'][0].get('delta', {})
                                    if 'content' in delta:
                                        full_response += delta['content']
                            except json.JSONDecodeError:
                                continue
                    
                    return {
                        "success": True,
                        "response": full_response,
                        "sources": [],
                        "metadata": {}
                    }
                else:
                    error_text = await response.text()
                    logger.error(f"RAG query failed: {response.status} - {error_text}")
                    return {
                        "success": False,
                        "error": f"HTTP {response.status}: {error_text}",
                        "response": "",
                        "sources": [],
                        "metadata": {}
                    }
                    
        except Exception as e:
            logger.error(f"Query failed: {e}")
            return {
                "success": False,
                "error": str(e),
                "response": "",
                "sources": [],
                "metadata": {}
            }
    
    async def process_batch(self, batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Process a batch of queries"""
        results = []
        
        # Check health before processing
        if not await self.health_check():
            logger.error("RAG pipeline is not healthy, skipping batch")
            return [{"success": False, "error": "Pipeline unhealthy"} for _ in batch]
        
        # Process queries concurrently
        tasks = []
        for item in batch:
            query = item.get("input", {}).get("query", "")
            context = item.get("input", {}).get("context", {})
            task = self.query_rag_pipeline(query, context)
            tasks.append(task)
        
        # Wait for all queries to complete
        batch_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for i, result in enumerate(batch_results):
            if isinstance(result, Exception):
                results.append({
                    "success": False,
                    "error": str(result),
                    "response": "",
                    "sources": [],
                    "metadata": {}
                })
            else:
                results.append(result)
        
        return results

class RAGGenAIPerfAdapter:
    """Adapter class to integrate with GenAI-Perf"""
    
    def __init__(self):
        self.frontend = RAGCustomFrontend()
    
    async def initialize(self):
        """Initialize the frontend"""
        await self.frontend.__aenter__()
    
    async def cleanup(self):
        """Cleanup resources"""
        await self.frontend.__aexit__(None, None, None)
    
    async def send_request(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Send a single request to the RAG pipeline"""
        query = payload.get("input", {}).get("query", "")
        context = payload.get("input", {}).get("context", {})
        
        start_time = time.time()
        result = await self.frontend.query_rag_pipeline(query, context)
        end_time = time.time()
        
        # Add timing information
        result["request_time"] = (end_time - start_time) * 1000  # Convert to ms
        result["timestamp"] = start_time
        
        return result
    
    async def send_batch(self, batch: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Send a batch of requests to the RAG pipeline"""
        return await self.frontend.process_batch(batch)

# Example usage for GenAI-Perf integration
async def main():
    """Example usage of the RAG custom frontend"""
    adapter = RAGGenAIPerfAdapter()
    
    try:
        await adapter.initialize()
        
        # Example query
        test_payload = {
            "input": {
                "query": "What is machine learning?",
                "context": {
                    "answer_type": "factual",
                    "difficulty": "easy"
                }
            }
        }
        
        result = await adapter.send_request(test_payload)
        print(f"Query result: {json.dumps(result, indent=2)}")
        
    finally:
        await adapter.cleanup()

if __name__ == "__main__":
    asyncio.run(main())
