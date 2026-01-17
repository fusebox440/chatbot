#!/bin/bash
# Medical RAG Chatbot - Development Scripts

# ===== SETUP =====

setup_dev_environment() {
    """Set up development environment"""
    echo "Setting up development environment..."
    
    # Create virtual environment
    python -m venv venv
    
    # Activate (depends on OS)
    if [[ "$OSTYPE" == "msys" || "$OSTYPE" == "win32" ]]; then
        source venv/Scripts/activate
    else
        source venv/bin/activate
    fi
    
    # Install dependencies
    cd backend
    pip install -r requirements.txt
    cd ..
    
    cd frontend
    npm install
    cd ..
    
    echo "Development environment ready!"
}

# ===== DOCKER =====

docker_up() {
    """Start all Docker services"""
    echo "Starting Docker services..."
    docker-compose up -d
    echo "Services started. Check with: docker-compose ps"
}

docker_down() {
    """Stop all Docker services"""
    echo "Stopping Docker services..."
    docker-compose down
}

docker_clean() {
    """Remove all containers and volumes (DANGEROUS)"""
    echo "WARNING: This will remove all data!"
    read -p "Continue? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        docker-compose down -v
        echo "Cleaned!"
    fi
}

# ===== TESTING =====

run_tests() {
    """Run all tests"""
    echo "Running tests..."
    pytest tests/ -v --cov=app
}

run_unit_tests() {
    """Run unit tests only"""
    echo "Running unit tests..."
    pytest tests/unit -v
}

# ===== LOGGING & MONITORING =====

view_logs() {
    """View Docker logs"""
    if [ -z "$1" ]; then
        docker-compose logs -f
    else
        docker-compose logs -f $1
    fi
}

# ===== UTILITIES =====

generate_secret_key() {
    """Generate a secure secret key"""
    python -c "import secrets; print(secrets.token_urlsafe(32))"
}

print_urls() {
    """Print service URLs"""
    echo "Service URLs:"
    echo "  Frontend:   http://localhost:3000"
    echo "  Backend:    http://localhost:8000"
    echo "  API Docs:   http://localhost:8000/api/docs"
    echo "  Health:     http://localhost:8000/health"
}

# ===== MAIN =====

if [ -z "$1" ]; then
    echo "Medical RAG Chatbot - Development Commands"
    echo ""
    echo "Usage: ./scripts/dev.sh [command]"
    echo ""
    echo "Commands:"
    echo "  setup             - Set up development environment"
    echo "  docker-up         - Start Docker services"
    echo "  docker-down       - Stop Docker services"
    echo "  docker-clean      - Remove containers & volumes"
    echo "  tests             - Run all tests"
    echo "  unit-tests        - Run unit tests"
    echo "  logs [service]    - View logs"
    echo "  secret            - Generate secret key"
    echo "  urls              - Print service URLs"
else
    case $1 in
        setup) setup_dev_environment ;;
        docker-up) docker_up ;;
        docker-down) docker_down ;;
        docker-clean) docker_clean ;;
        tests) run_tests ;;
        unit-tests) run_unit_tests ;;
        logs) view_logs $2 ;;
        secret) generate_secret_key ;;
        urls) print_urls ;;
        *) echo "Unknown command: $1" ;;
    esac
fi
