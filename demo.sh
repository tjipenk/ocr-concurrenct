#!/bin/bash
echo "OCR Concurrent API Demo"
echo "======================"

# Check if services are running
echo "Checking services..."
if ! curl -s http://localhost:8000/health > /dev/null; then
    echo "❌ FastAPI server not running. Starting it..."
    cd /Users/alvinf/App/Project/opencode-demo/ocr-concurrenct
    nohup uvicorn app.main:app --host 0.0.0.0 --port 8000 > fastapi.log 2>&1 &
    sleep 3
fi

if ! curl -s http://localhost:8001/health > /dev/null; then
    echo "❌ Mock LLM server not running. Starting it..."
    cd /Users/alvinf/App/Project/opencode-demo/ocr-concurrenct
    nohup python llm_mock_server.py > llm_server.log 2>&1 &
    sleep 2
fi

if ! redis-cli ping > /dev/null; then
    echo "❌ Redis not running. Starting it..."
    brew services start redis
    sleep 2
fi

echo "✅ All services are running!"
echo ""

# Demo workflow
echo "📋 Demo Workflow:"
echo "1. Upload a file for OCR processing"
echo "2. Check task status (initially pending/processing)"
echo "3. Wait for completion"
echo "4. Retrieve results"
echo ""

# Upload a test file
echo "📤 Step 1: Uploading test file..."
TASK_ID=$(curl -s -X POST "http://localhost:8000/api/v1/tasks/upload" \
  -H "Authorization: Bearer demo-token" \
  -F "file=@README.md" | jq -r '.task_id')

if [ "$TASK_ID" = "null" ] || [ -z "$TASK_ID" ]; then
    echo "❌ Failed to upload file"
    exit 1
fi

echo "✅ File uploaded successfully!"
echo "   Task ID: $TASK_ID"
echo ""

# Check initial status
echo "🔍 Step 2: Checking initial task status..."
STATUS_RESPONSE=$(curl -s "http://localhost:8000/api/v1/tasks/$TASK_ID" \
  -H "Authorization: Bearer demo-token")
STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status')
echo "   Status: $STATUS"
echo ""

# Wait for processing and check status periodically
echo "⏳ Step 3: Waiting for processing to complete..."
COMPLETED=false
ATTEMPTS=0
MAX_ATTEMPTS=10

while [ "$COMPLETED" = false ] && [ $ATTEMPTS -lt $MAX_ATTEMPTS ]; do
    sleep 3
    ATTEMPTS=$((ATTEMPTS + 1))
    
    STATUS_RESPONSE=$(curl -s "http://localhost:8000/api/v1/tasks/$TASK_ID" \
      -H "Authorization: Bearer demo-token")
    STATUS=$(echo "$STATUS_RESPONSE" | jq -r '.status')
    
    echo "   Attempt $ATTEMPTS: Status = $STATUS"
    
    if [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ]; then
        COMPLETED=true
        break
    fi
done

echo ""
if [ "$COMPLETED" = true ]; then
    echo "✅ Step 4: Task completed! Retrieving results..."
    echo "$STATUS_RESPONSE" | jq '.'
else
    echo "⏳ Task is still processing after $MAX_ATTEMPTS attempts"
    echo "   You can continue checking with:"
    echo "   curl -s \"http://localhost:8000/api/v1/tasks/$TASK_ID\" -H \"Authorization: Bearer demo-token\""
fi

echo ""
echo "🎉 Demo completed!"
echo ""
echo "To test with your own files:"
echo "curl -X POST \"http://localhost:8000/api/v1/tasks/upload\" \\"
echo "  -H \"Authorization: Bearer YOUR_TOKEN\" \\"
echo "  -F \"file=@/path/to/your/file.pdf\""
echo ""
echo "To check task status:"
echo "curl -s \"http://localhost:8000/api/v1/tasks/TASK_ID\" \\"
echo "  -H \"Authorization: Bearer YOUR_TOKEN\""