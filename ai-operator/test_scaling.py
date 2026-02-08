#!/usr/bin/env python3
"""
Test script for AI DevOps Operator natural language scaling commands
"""

import sys
import os
from pathlib import Path

# Add the parent directory to the path so we can import the operator
sys.path.insert(0, str(Path(__file__).parent))

from ai-operator.operator import AIDevOpsOperator


def test_scaling_commands():
    """Test various natural language scaling commands"""
    print("Testing AI DevOps Operator Natural Language Scaling Commands")
    print("=" * 60)
    
    operator = AIDevOpsOperator()
    
    # Test commands for scaling
    test_commands = [
        "scale frontend-deployment to 3 replicas",
        "set backend-deployment replicas to 4",
        "increase frontend-deployment by +1",
        "decrease backend-deployment by -1",
        "scale deployment frontend-deployment to 2",
        "scale deployment backend-deployment to 5"
    ]
    
    print(f"Testing in namespace: {operator.namespace}\n")
    
    for i, cmd in enumerate(test_commands, 1):
        print(f"{i}. Testing command: '{cmd}'")
        
        try:
            result = operator.process_natural_language_command(cmd)
            
            if result['success']:
                print("   ✅ Success!")
                if 'output' in result and result['output'].strip():
                    print(f"   Output: {result['output'].strip()[:100]}...")
            else:
                print("   ❌ Failed!")
                if 'error' in result and result['error']:
                    print(f"   Error: {result['error'][:100]}...")
                    
        except Exception as e:
            print(f"   ❌ Exception: {str(e)}")
        
        print()
    
    # Test specific scaling methods
    print("Testing specific scaling methods:")
    print("-" * 40)
    
    # Test frontend scaling
    print("Scaling frontend to 3 replicas...")
    result = operator.scale_frontend(3)
    if result['success']:
        print("✅ Frontend scaled successfully")
    else:
        print(f"❌ Frontend scaling failed: {result.get('error', 'Unknown error')}")
    
    # Test backend scaling
    print("Scaling backend to 2 replicas...")
    result = operator.scale_backend(2)
    if result['success']:
        print("✅ Backend scaled successfully")
    else:
        print(f"❌ Backend scaling failed: {result.get('error', 'Unknown error')}")
    
    # Get current replica counts
    print("\nChecking current replica counts:")
    print("-" * 40)
    
    frontend_replicas = operator.get_current_replicas('frontend-deployment')
    backend_replicas = operator.get_current_replicas('backend-deployment')
    
    print(f"Frontend replicas: {frontend_replicas}")
    print(f"Backend replicas: {backend_replicas}")


if __name__ == "__main__":
    test_scaling_commands()