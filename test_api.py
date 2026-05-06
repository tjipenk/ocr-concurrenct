#!/usr/bin/env python3
"""
Test script to demonstrate the OCR concurrent API functionality.
This script shows how to use the API endpoints.
"""

import requests
import json
import time
import os

# Configuration
BASE_URL = "http://localhost:8000"
API_BASE = f"{BASE_URL}/api/v1"

def test_health_check():
    """Test the health check endpoint."""
    print("Testing health check...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Health check response: {response.json()}")
    assert response.status_code == 200
    print("✓ Health check passed\n")

def test_upload_file():
    """Test file upload endpoint."""
    print("Testing file upload...")
    
    # Create a test file
    test_content = b"This is a test file for OCR processing."
    files = {'file': ('test.txt', test_content, 'text/plain')}
    headers = {"Authorization": "Bearer demo-token"}
    
    response = requests.post(f"{API_BASE}/tasks/upload", files=files, headers=headers)
    print(f"Upload response status: {response.status_code}")
    print(f"Upload response: {response.json()}")
    
    assert response.status_code == 200
    data = response.json()
    assert "task_id" in data
    assert data["status"] == "pending"
    
    task_id = data["task_id"]
    print(f"✓ File upload passed, task_id: {task_id}\n")
    return task_id

def test_get_task_status(task_id):
    """Test getting task status."""
    print(f"Testing task status for task_id: {task_id}...")
    
    headers = {"Authorization": "Bearer demo-token"}
    
    # Check initial status
    response = requests.get(f"{API_BASE}/tasks/{task_id}", headers=headers)
    print(f"Initial status response: {response.json()}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["task_id"] == task_id
    assert data["status"] in ["pending", "processing"]  # Could be either depending on timing
    
    print("✓ Task status check passed\n")
    return data

def test_list_tasks():
    """Test listing tasks."""
    print("Testing task list...")
    
    headers = {"Authorization": "Bearer demo-token"}
    response = requests.get(f"{API_BASE}/tasks", headers=headers)
    print(f"Task list response: {response.json()}")
    
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    
    print("✓ Task list passed\n")
    return data

def main():
    """Run all tests."""
    print("Starting OCR Concurrent API Tests\n")
    
    try:
        # Test health check
        test_health_check()
        
        # Test file upload
        task_id = test_upload_file()
        
        # Test task status
        task_info = test_get_task_status(task_id)
        
        # Test task list
        tasks = test_list_tasks()
        
        print("All tests passed! 🎉")
        print("\nSummary:")
        print(f"- Created task: {task_id}")
        print(f"- Initial status: {task_info['status']}")
        print(f"- Total tasks in system: {len(tasks)}")
        
    except Exception as e:
        print(f"❌ Test failed with error: {e}")
        raise

if __name__ == "__main__":
    main()