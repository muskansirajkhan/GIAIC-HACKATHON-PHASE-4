#!/usr/bin/env python3
"""
CLI for the AI DevOps Operator
Provides a command-line interface to interact with the AI operator
"""

import argparse
import sys
import os
import json
from pathlib import Path

# Add the parent directory to the path so we can import the operator
sys.path.insert(0, str(Path(__file__).parent))

from operator import AIDevOpsOperator


def main():
    parser = argparse.ArgumentParser(description="AI DevOps Operator CLI")
    parser.add_argument("command", nargs="*", help="Natural language command to execute")
    parser.add_argument("--namespace", "-n", default="todo-app", help="Kubernetes namespace (default: todo-app)")
    parser.add_argument("--interactive", "-i", action="store_true", help="Interactive mode")
    parser.add_argument("--file", "-f", help="Read commands from a file")
    
    args = parser.parse_args()
    
    operator = AIDevOpsOperator()
    
    if args.interactive:
        interactive_mode(operator, args.namespace)
    elif args.file:
        process_file(operator, args.file, args.namespace)
    elif args.command:
        command = " ".join(args.command)
        result = operator.process_natural_language_command(command, args.namespace)
        print_result(result)
    else:
        parser.print_help()


def interactive_mode(operator, namespace):
    """Run the operator in interactive mode"""
    print(f"AI DevOps Operator Interactive Mode")
    print(f"Namespace: {namespace}")
    print("Enter natural language commands (type 'quit' or 'exit' to quit):")
    
    while True:
        try:
            command = input("\n> ").strip()
            if command.lower() in ['quit', 'exit', 'q']:
                break
            if not command:
                continue
                
            result = operator.process_natural_language_command(command, namespace)
            print_result(result)
            
        except KeyboardInterrupt:
            print("\nGoodbye!")
            break
        except EOFError:
            print("\nGoodbye!")
            break


def process_file(operator, filepath, namespace):
    """Process commands from a file"""
    try:
        with open(filepath, 'r') as f:
            commands = f.readlines()
        
        for i, command in enumerate(commands):
            command = command.strip()
            if not command or command.startswith('#'):
                continue
                
            print(f"[{i+1}] Processing: {command}")
            result = operator.process_natural_language_command(command, namespace)
            print_result(result)
            
    except FileNotFoundError:
        print(f"Error: File '{filepath}' not found.")
    except Exception as e:
        print(f"Error processing file: {str(e)}")


def print_result(result):
    """Print the result in a formatted way"""
    if result['success']:
        print("✅ Success!")
        if 'output' in result and result['output'].strip():
            print("Output:")
            print(result['output'])
    else:
        print("❌ Failed!")
        if 'error' in result and result['error']:
            print(f"Error: {result['error']}")
        if 'output' in result and result['output']:
            print(f"Output: {result['output']}")
    
    print("-" * 50)


if __name__ == "__main__":
    main()