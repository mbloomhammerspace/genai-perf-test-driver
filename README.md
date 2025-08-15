# RAG Pipeline Performance Testing with Curator and GenAI-Perf

This project provides a comprehensive solution for testing RAG (Retrieval-Augmented Generation) pipeline performance using NVIDIA's Curator-inspired question generation and GenAI-Perf for load testing. It's designed to work with Common Crawl PDF data and integrates with chain server endpoints.

## Overview

The system consists of two main components:

1. **Question Generator**: Uses Curator-inspired techniques to generate realistic questions from Common Crawl PDF data
2. **Performance Tester**: Uses GenAI-Perf to simulate multiple users querying the RAG pipeline

## Features

- **Curator-inspired Question Generation**: Generates diverse, realistic questions from PDF content
- **GenAI-Perf Integration**: Comprehensive performance testing with configurable load patterns
- **Chain Server Support**: Integrates with chain server endpoints for RAG queries
- **Multiple Output Formats**: Supports various question and result formats
- **Comprehensive Reporting**: Generates detailed performance reports
- **Configurable Workflows**: Flexible command-line options for different testing scenarios

## Prerequisites

- Python 3.8+
- OpenAI API key
- GenAI-Perf installed (`pip install genai-perf`)
- Common Crawl PDF data extracted to `./extracted_pdfs/`
- RAG pipeline running (chain server or direct endpoint)

## Installation

1. Clone this repository:
```bash
git clone <repository-url>
cd genai-perf-automation
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install GenAI-Perf:
```bash
pip install genai-perf
```

4. Set up environment variables:
```bash
cp env.example .env
# Edit .env with your configuration
```

## Configuration

Create a `.env` file with the following variables:

```env
# OpenAI API Configuration
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_API_BASE=https://api.openai.com/v1

# RAG Pipeline Configuration
RAG_ENDPOINT_URL=http://localhost:8000
CHAIN_SERVER_URL=http://localhost:8001

# Curator Configuration
CURATOR_MODEL_NAME=gpt-4
CURATOR_MAX_QUESTIONS=1000
CURATOR_BATCH_SIZE=10

# GenAI-Perf Configuration
GENAI_PERF_CONCURRENCY=10
GENAI_PERF_REQUEST_RATE=50.0
GENAI_PERF_MEASUREMENT_INTERVAL=60

# Common Crawl Configuration
COMMON_CRAWL_DATA_DIR=./common_crawl_data
PDF_EXTRACT_DIR=./extracted_pdfs
```

## Usage

### Complete Workflow

Run the entire workflow (question generation + performance testing):

```bash
python main.py
```

### Question Generation Only

Generate questions from PDF data without running performance tests:

```bash
python main.py --questions-only
```

### Performance Testing Only

Run performance tests using existing questions:

```bash
python main.py --performance-only
```

### Force Regenerate Questions

Force regeneration of questions even if they already exist:

```bash
python main.py --force-regenerate
```

### Custom Questions File

Use a specific questions file for performance testing:

```bash
python main.py --performance-only --questions-file path/to/questions.json
```

### Skip Report Generation

Run tests without generating performance reports:

```bash
python main.py --skip-report
```

## Project Structure

```
genai-perf-automation/
├── main.py                     # Main orchestration script
├── question_generator.py       # Curator-inspired question generation
├── genai_perf_runner.py       # GenAI-Perf integration and runner
├── rag_custom_frontend.py     # Custom frontend for RAG pipeline
├── requirements.txt           # Python dependencies
├── env.example               # Environment variables template
├── README.md                 # This file
├── extracted_pdfs/           # Common Crawl PDF data
├── generated_questions/      # Generated questions and payloads
└── genai_perf_results/      # Performance test results
```

## Question Generation Process

The question generator uses a Curator-inspired approach:

1. **PDF Processing**: Extracts text from Common Crawl PDF files
2. **Text Chunking**: Splits text into manageable chunks for processing
3. **Question Generation**: Uses OpenAI API to generate diverse questions
4. **Metadata Addition**: Adds context, difficulty, and source information
5. **Format Conversion**: Creates GenAI-Perf compatible payloads

### Question Types Generated

- **Factual Questions**: Basic information retrieval
- **Analytical Questions**: Complex reasoning and analysis
- **Comparative Questions**: Comparing concepts or ideas
- **Follow-up Questions**: Conversational context questions

## Performance Testing

The performance testing system:

1. **Load Configuration**: Configurable concurrency and request rates
2. **Endpoint Integration**: Supports both chain server and direct RAG endpoints
3. **Streaming Support**: Handles streaming responses from RAG pipeline
4. **Error Handling**: Robust error handling and retry logic
5. **Metrics Collection**: Comprehensive performance metrics

### Key Metrics

- **Request Throughput**: Requests per second
- **Token Throughput**: Output tokens per second
- **Time to First Token**: Latency to first response
- **Inter Token Latency**: Time between tokens
- **Request Latency**: Total request processing time
- **Percentile Latencies**: P50, P90, P99 latencies

## Integration with Chain Server

The system integrates with chain server endpoints as referenced in the [phaser project](https://github.com/mbloomhammerspace/phaser):

- **Health Checks**: Monitors chain server health
- **RAG Queries**: Sends queries to `/v1/rag/query` endpoint
- **Fallback Support**: Falls back to direct RAG endpoint if needed
- **Authentication**: Supports API key authentication

## Output Files

### Question Generation Outputs

- `generated_questions/curator_questions.json`: Complete questions with metadata
- `generated_questions/genai_perf_payload.json`: GenAI-Perf compatible format
- `generated_questions/questions.jsonl`: JSONL format for easy processing

### Performance Test Outputs

- `genai_perf_results/rag_pipeline_profile.json`: GenAI-Perf profile data
- `genai_perf_results/rag_pipeline_profile_genai_perf.json`: Processed metrics
- `genai_perf_results/rag_pipeline_profile_genai_perf.csv`: CSV format metrics
- `genai_perf_results/performance_report.md`: Human-readable report

## Customization

### Adding New Question Types

Modify the `generate_questions_for_chunk` method in `question_generator.py`:

```python
# Add new question types to the system prompt
system_prompt = """Generate questions that include:
1. Factual questions
2. Analytical questions
3. Comparative questions
4. Your new question type here
"""
```

### Custom RAG Pipeline Integration

Modify `rag_custom_frontend.py` to integrate with your specific RAG pipeline:

```python
async def query_rag_pipeline(self, query: str, context: Dict[str, Any] = None):
    # Add your custom RAG pipeline integration here
    pass
```

### Performance Test Configuration

Adjust performance parameters in the `.env` file or modify `genai_perf_runner.py`:

```python
# Modify these parameters for different load patterns
self.concurrency = 20
self.request_rate = 100.0
self.measurement_interval = 120
```

## Troubleshooting

### Common Issues

1. **No PDF files found**: Ensure PDFs are in `./extracted_pdfs/` directory
2. **OpenAI API errors**: Check your API key and rate limits
3. **GenAI-Perf not found**: Install with `pip install genai-perf`
4. **RAG pipeline unreachable**: Verify endpoint URLs and network connectivity

### Debug Mode

Enable verbose logging:

```bash
export LOG_LEVEL=DEBUG
python main.py
```

### Health Checks

Test individual components:

```bash
# Test question generation
python question_generator.py

# Test RAG frontend
python rag_custom_frontend.py

# Test GenAI-Perf runner
python genai_perf_runner.py --questions-file generated_questions/curator_questions.json
```

## Performance Optimization

### Question Generation

- **Batch Processing**: Adjust `CURATOR_BATCH_SIZE` for optimal throughput
- **Rate Limiting**: Respect OpenAI API rate limits
- **Parallel Processing**: Use multiple workers for large datasets

### Performance Testing

- **Concurrency Tuning**: Start with low concurrency and increase gradually
- **Request Rate**: Balance between realistic load and system capacity
- **Measurement Duration**: Longer intervals provide more stable metrics

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## References

- [NVIDIA GenAI-Perf Documentation](https://docs.nvidia.com/deeplearning/triton-inference-server/user-guide/docs/perf_analyzer/genai-perf/README.html)
- [NVIDIA Curator GitHub](https://github.com/NVIDIA-NeMo/Curator/tree/main/examples)
- [Chain Server Project](https://github.com/mbloomhammerspace/phaser)
- [Common Crawl](https://commoncrawl.org/)

## Support

For issues and questions:

1. Check the troubleshooting section
2. Review the logs in `rag_performance_test.log`
3. Open an issue on GitHub with detailed information
