#!/bin/bash

# Quick Start Script for RAG Pipeline Performance Testing
# This script sets up and runs the complete workflow

set -e  # Exit on any error

echo "============================================================"
echo "RAG Pipeline Performance Testing - Quick Start"
echo "============================================================"

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed or not in PATH"
    exit 1
fi

# Check if pip is available
if ! command -v pip &> /dev/null; then
    echo "❌ pip is not installed or not in PATH"
    exit 1
fi

echo "✅ Python and pip are available"

# Run setup script
echo ""
echo "Running setup..."
python3 setup.py

# Check if .env file exists and has OpenAI API key
if [ ! -f ".env" ]; then
    echo "❌ .env file not found. Please run setup.py first."
    exit 1
fi

# Check if OpenAI API key is set
if ! grep -q "OPENAI_API_KEY=your_openai_api_key_here" .env; then
    echo "✅ .env file appears to be configured"
else
    echo "⚠️  Please edit .env file and set your OpenAI API key"
    echo "   Then run this script again"
    exit 1
fi

# Check if PDF files exist
if [ ! -d "extracted_pdfs" ] || [ -z "$(ls -A extracted_pdfs 2>/dev/null)" ]; then
    echo "⚠️  No PDF files found in extracted_pdfs directory"
    echo "   Please add Common Crawl PDF files to ./extracted_pdfs/"
    echo "   Then run this script again"
    exit 1
fi

echo "✅ PDF files found"

# Ask user if they want to proceed
echo ""
echo "Ready to run the complete workflow:"
echo "1. Generate questions from PDF data"
echo "2. Run performance tests with GenAI-Perf"
echo ""
read -p "Do you want to proceed? (y/N): " -n 1 -r
echo

if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo ""
    echo "Starting complete workflow..."
    python3 main.py
else
    echo "Workflow cancelled"
    exit 0
fi
