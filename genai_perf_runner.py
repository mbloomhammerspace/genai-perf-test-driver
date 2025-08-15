#!/usr/bin/env python3
"""
GenAI-Perf Runner for RAG Pipeline Performance Testing
Uses generated questions to test the RAG pipeline with realistic load
"""

import os
import json
import subprocess
import logging
import time
from pathlib import Path
from typing import Dict, Any, List
from dotenv import load_dotenv
import argparse

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class GenAIPerfRunner:
    def __init__(self):
        self.rag_endpoint = os.getenv("RAG_ENDPOINT_URL", "http://localhost:8000")
        self.chain_server_url = os.getenv("CHAIN_SERVER_URL", "http://localhost:8001")
        self.concurrency = int(os.getenv("GENAI_PERF_CONCURRENCY", "10"))
        self.request_rate = float(os.getenv("GENAI_PERF_REQUEST_RATE", "50.0"))
        self.measurement_interval = int(os.getenv("GENAI_PERF_MEASUREMENT_INTERVAL", "60"))
        
        # Directories
        self.questions_dir = Path("./generated_questions")
        self.results_dir = Path("./genai_perf_results")
        self.results_dir.mkdir(exist_ok=True)
        
    def create_genai_perf_config(self, payload_file: Path) -> Dict[str, Any]:
        """Create GenAI-Perf configuration"""
        config = {
            "endpoint": {
                "url": self.rag_endpoint,
                "endpoint_type": "openai",
                "streaming": True
            },
            "input": {
                "input_file": str(payload_file),
                "input_file_type": "json"
            },
            "profiling": {
                "concurrency": self.concurrency,
                "request_rate": self.request_rate,
                "measurement_interval": self.measurement_interval,
                "stability_percentage": 5.0
            },
            "output": {
                "artifact_dir": str(self.results_dir),
                "generate_plots": True,
                "profile_export_file": "rag_pipeline_profile.json"
            }
        }
        return config
    
    def save_config(self, config: Dict[str, Any], config_path: Path):
        """Save configuration to file"""
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)
        logger.info(f"Saved GenAI-Perf config to {config_path}")
    
    def run_genai_perf(self, config_path: Path) -> bool:
        """Run GenAI-Perf with the given configuration"""
        try:
            # Build the genai-perf command
            cmd = [
                "genai-perf", "profile",
                "-f", str(config_path),
                "--verbose"
            ]
            
            logger.info(f"Running GenAI-Perf with command: {' '.join(cmd)}")
            
            # Run the command
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )
            
            if result.returncode == 0:
                logger.info("GenAI-Perf completed successfully!")
                logger.info(f"Output: {result.stdout}")
                return True
            else:
                logger.error(f"GenAI-Perf failed with return code {result.returncode}")
                logger.error(f"Error output: {result.stderr}")
                return False
                
        except subprocess.TimeoutExpired:
            logger.error("GenAI-Perf timed out after 1 hour")
            return False
        except Exception as e:
            logger.error(f"Error running GenAI-Perf: {e}")
            return False
    
    def create_custom_payload_format(self, questions_file: Path) -> Path:
        """Create a custom payload format for the RAG pipeline"""
        custom_payload_path = self.questions_dir / "custom_rag_payload.json"
        
        with open(questions_file, 'r') as f:
            data = json.load(f)
        
        questions = data.get("questions", [])
        
        # Format for RAG pipeline with chain server
        custom_payload = []
        for i, question_data in enumerate(questions):
            custom_payload.append({
                "id": i,
                "input": {
                    "query": question_data["question"],
                    "context": {
                        "answer_type": question_data.get("answer_type", "factual"),
                        "difficulty": question_data.get("difficulty", "medium"),
                        "source_chunk": question_data.get("source_chunk", "")
                    }
                },
                "expected_output": {
                    "answer_type": question_data.get("answer_type", "factual"),
                    "difficulty": question_data.get("difficulty", "medium")
                }
            })
        
        with open(custom_payload_path, 'w') as f:
            json.dump(custom_payload, f, indent=2)
        
        logger.info(f"Created custom RAG payload: {custom_payload_path}")
        return custom_payload_path
    
    def create_chain_server_config(self) -> Path:
        """Create configuration for chain server integration"""
        chain_config_path = self.results_dir / "chain_server_config.json"
        
        config = {
            "chain_server": {
                "url": self.chain_server_url,
                "endpoints": {
                    "rag_query": "/v1/rag/query",
                    "health_check": "/health"
                }
            },
            "rag_pipeline": {
                "embedding_model": "text-embedding-ada-002",
                "llm_model": "gpt-4",
                "max_tokens": 1000,
                "temperature": 0.7
            },
            "performance": {
                "timeout": 30,
                "retry_attempts": 3,
                "batch_size": 1
            }
        }
        
        with open(chain_config_path, 'w') as f:
            json.dump(config, f, indent=2)
        
        logger.info(f"Created chain server config: {chain_config_path}")
        return chain_config_path
    
    def run_performance_test(self, questions_file: Path = None):
        """Run the complete performance test"""
        if questions_file is None:
            questions_file = self.questions_dir / "curator_questions.json"
        
        if not questions_file.exists():
            logger.error(f"Questions file not found: {questions_file}")
            return False
        
        logger.info("Starting RAG pipeline performance test...")
        
        # Create custom payload format
        custom_payload = self.create_custom_payload_format(questions_file)
        
        # Create chain server config
        chain_config = self.create_chain_server_config()
        
        # Create GenAI-Perf config
        config = self.create_genai_perf_config(custom_payload)
        config_path = self.results_dir / "genai_perf_config.json"
        self.save_config(config, config_path)
        
        # Run GenAI-Perf
        success = self.run_genai_perf(config_path)
        
        if success:
            logger.info("Performance test completed successfully!")
            logger.info(f"Results saved in: {self.results_dir}")
        else:
            logger.error("Performance test failed!")
        
        return success
    
    def generate_report(self):
        """Generate a summary report of the performance test"""
        report_path = self.results_dir / "performance_report.md"
        
        # Look for GenAI-Perf results
        profile_file = self.results_dir / "rag_pipeline_profile_genai_perf.json"
        
        if profile_file.exists():
            with open(profile_file, 'r') as f:
                profile_data = json.load(f)
            
            # Extract key metrics
            metrics = profile_data.get("metrics", {})
            
            report_content = f"""# RAG Pipeline Performance Report

## Test Configuration
- **Endpoint**: {self.rag_endpoint}
- **Concurrency**: {self.concurrency}
- **Request Rate**: {self.request_rate} req/s
- **Measurement Interval**: {self.measurement_interval}s

## Key Metrics

### Throughput
- **Request Throughput**: {metrics.get('request_throughput', 'N/A')} req/s
- **Token Throughput**: {metrics.get('output_token_throughput', 'N/A')} tokens/s

### Latency
- **Time to First Token**: {metrics.get('time_to_first_token', 'N/A')} ms
- **Inter Token Latency**: {metrics.get('inter_token_latency', 'N/A')} ms
- **Request Latency**: {metrics.get('request_latency', 'N/A')} ms

### Percentiles
- **P50 Latency**: {metrics.get('request_latency_p50', 'N/A')} ms
- **P90 Latency**: {metrics.get('request_latency_p90', 'N/A')} ms
- **P99 Latency**: {metrics.get('request_latency_p99', 'N/A')} ms

## Test Results
- **Total Requests**: {metrics.get('total_requests', 'N/A')}
- **Successful Requests**: {metrics.get('successful_requests', 'N/A')}
- **Failed Requests**: {metrics.get('failed_requests', 'N/A')}

Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}
"""
        else:
            report_content = f"""# RAG Pipeline Performance Report

## Test Configuration
- **Endpoint**: {self.rag_endpoint}
- **Concurrency**: {self.concurrency}
- **Request Rate**: {self.request_rate} req/s
- **Measurement Interval**: {self.measurement_interval}s

## Status
Performance test results not found. Please check the logs for any errors.

Generated on: {time.strftime('%Y-%m-%d %H:%M:%S')}
"""
        
        with open(report_path, 'w') as f:
            f.write(report_content)
        
        logger.info(f"Performance report generated: {report_path}")

def main():
    parser = argparse.ArgumentParser(description="Run GenAI-Perf performance tests on RAG pipeline")
    parser.add_argument("--questions-file", type=str, help="Path to questions file")
    parser.add_argument("--generate-report", action="store_true", help="Generate performance report")
    
    args = parser.parse_args()
    
    runner = GenAIPerfRunner()
    
    if args.questions_file:
        questions_file = Path(args.questions_file)
    else:
        questions_file = None
    
    # Run performance test
    success = runner.run_performance_test(questions_file)
    
    if success and args.generate_report:
        runner.generate_report()

if __name__ == "__main__":
    main()
