#!/bin/bash

# Ecommerce API - Run Script

echo "Starting Ecommerce API Server..."
echo "API will be available at http://localhost:8000"
echo "UI will be available at http://localhost:8000"
echo "API docs will be available at http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

