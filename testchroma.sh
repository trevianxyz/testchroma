#!/bin/bash

# ChromaDB Collection Inspector - Shell Script Wrapper
# Usage: ./testchroma [options]

set -euo pipefail

# Default values
CHROMA_PATH="${CHROMA_PATH:-.chromadb}"
CHROMA_COLLECTION="${CHROMA_COLLECTION:-test_collection}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON_SCRIPT="${SCRIPT_DIR}/testchroma.py"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Function to print colored output
print_color() {
    local color=$1
    shift
    echo -e "${color}$*${NC}"
}

# Function to show help
show_help() {
    cat << EOF
ChromaDB Collection Inspector

USAGE:
    $0 [OPTIONS]

OPTIONS:
    -p, --path PATH           ChromaDB persist directory (default: \$CHROMA_PATH or .chromadb)
    -c, --collection NAME     Collection name to inspect (default: \$CHROMA_COLLECTION or test_collection)
    -l, --limit NUM           Number of documents to preview (default: 100)
    -h, --head NUM            Embedding components to show (default: 8)
    -i, --index NUM           Specific embedding index to highlight (default: 5)
    --list-only               Only list collections, don't preview
    --help                    Show this help message

ENVIRONMENT VARIABLES:
    CHROMA_PATH              Default ChromaDB directory path
    CHROMA_COLLECTION        Default collection name

EXAMPLES:
    $0 --list-only                                    # List all collections
    $0 -c my_collection                               # Preview specific collection
    $0 -p ./my_chroma_db -c my_data                  # Use different path
    $0 -c my_collection -l 50 -h 12                  # Custom limits
    $0 --collection educational_content --limit 20   # Preview with limits

QUICK COMMANDS:
    $0 list                                           # Alias for --list-only
    $0 collections                                    # Alias for --list-only
    $0 ls                                             # Alias for --list-only

EOF
}

# Function to check dependencies
check_dependencies() {
    local missing_deps=()
    
    # Check if Python script exists
    if [[ ! -f "$PYTHON_SCRIPT" ]]; then
        print_color $RED "Error: testchroma.py not found at $PYTHON_SCRIPT"
        exit 1
    fi
    
    # Check if uv is available
    if ! command -v uv &> /dev/null; then
        missing_deps+=("uv")
    fi
    
    # Check if python is available
    if ! command -v python3 &> /dev/null; then
        missing_deps+=("python3")
    fi
    
    if [[ ${#missing_deps[@]} -gt 0 ]]; then
        print_color $RED "Error: Missing dependencies: ${missing_deps[*]}"
        print_color $YELLOW "Please install missing dependencies and try again."
        exit 1
    fi
}

# Function to run the Python script
run_python_script() {
    local args=("$@")
    
    print_color $BLUE "Running ChromaDB Inspector..."
    print_color $CYAN "Command: uv run python $PYTHON_SCRIPT ${args[*]}"
    echo
    
    # Run the Python script with uv
    uv run python "$PYTHON_SCRIPT" "${args[@]}"
}

# Function to handle quick commands
handle_quick_commands() {
    case "$1" in
        "list"|"collections"|"ls")
            run_python_script --list-only
            exit 0
            ;;
        "help"|"-h"|"--help")
            show_help
            exit 0
            ;;
    esac
}

# Main function
main() {
    # Handle quick commands first
    if [[ $# -eq 1 ]]; then
        handle_quick_commands "$1"
    fi
    
    # Check dependencies
    check_dependencies
    
    # Parse arguments
    local python_args=()
    
    while [[ $# -gt 0 ]]; do
        case $1 in
            -p|--path)
                python_args+=("--path" "$2")
                shift 2
                ;;
            -c|--collection)
                python_args+=("--collection" "$2")
                shift 2
                ;;
            -l|--limit)
                python_args+=("--limit" "$2")
                shift 2
                ;;
            -h|--head)
                python_args+=("--head" "$2")
                shift 2
                ;;
            -i|--index)
                python_args+=("--show-index" "$2")
                shift 2
                ;;
            --list-only)
                python_args+=("--list-only")
                shift
                ;;
            --help)
                show_help
                exit 0
                ;;
            -*)
                print_color $RED "Error: Unknown option $1"
                print_color $YELLOW "Use --help for usage information"
                exit 1
                ;;
            *)
                # Handle positional arguments (collection names)
                python_args+=("--collection" "$1")
                shift
                ;;
        esac
    done
    
    # Run the Python script
    run_python_script "${python_args[@]}"
}

# Run main function with all arguments
main "$@"
