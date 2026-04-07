#!/bin/bash

# Docker deployment script for AI Telegram Bot

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Check if Docker is installed
check_docker() {
    if ! command -v docker &> /dev/null; then
        print_error "Docker is not installed. Please install Docker first."
        exit 1
    fi
    
    if ! command -v docker-compose &> /dev/null; then
        print_error "Docker Compose is not installed. Please install Docker Compose first."
        exit 1
    fi
    
    print_status "Docker and Docker Compose are installed"
}

# Check if .env file exists
check_env_file() {
    if [ ! -f ".env" ]; then
        print_error ".env file not found. Please create it with your bot credentials."
        print_warning "Example .env file:"
        echo "TELEGRAM_BOT_TOKEN=your_bot_token"
        echo "GIGACHAT_CLIENT_ID=your_client_id"
        echo "GIGACHAT_AUTH_KEY=your_auth_key"
        echo "GIGACHAT_SCOPE=GIGACHAT_API_PERS"
        echo "GIGACHAT_VERIFY_SSL_CERTS=false"
        exit 1
    fi
    
    print_status ".env file found"
}

# Build and start containers
build_and_start() {
    print_status "Building Docker image..."
    docker-compose build
    
    print_status "Starting containers..."
    docker-compose up -d
    
    print_status "Bot is now running in Docker container!"
}

# Show logs
show_logs() {
    docker-compose logs -f ai-telegram-bot
}

# Stop containers
stop_containers() {
    print_status "Stopping containers..."
    docker-compose down
    print_status "Containers stopped"
}

# Restart containers
restart_containers() {
    print_status "Restarting containers..."
    docker-compose restart
    print_status "Containers restarted"
}

# Show container status
show_status() {
    print_status "Container status:"
    docker-compose ps
    
    print_status "\nBot health check:"
    docker-compose exec ai-telegram-bot python3 -c "import os; print('Bot is running!' if os.path.exists('/app/.env') else 'Configuration missing')"
}

# Clean up
cleanup() {
    print_status "Cleaning up Docker resources..."
    docker-compose down -v --rmi all
    docker system prune -f
    print_status "Cleanup completed"
}

# Main menu
main_menu() {
    echo -e "\n${GREEN}AI Telegram Bot - Docker Management${NC}"
    echo "1. Build and Start"
    echo "2. Show Logs"
    echo "3. Stop"
    echo "4. Restart"
    echo "5. Status"
    echo "6. Cleanup"
    echo "7. Exit"
    
    read -p "Choose an option (1-7): " choice
    
    case $choice in
        1)
            check_docker
            check_env_file
            build_and_start
            ;;
        2)
            show_logs
            ;;
        3)
            stop_containers
            ;;
        4)
            restart_containers
            ;;
        5)
            show_status
            ;;
        6)
            cleanup
            ;;
        7)
            print_status "Goodbye!"
            exit 0
            ;;
        *)
            print_error "Invalid option. Please choose 1-7."
            main_menu
            ;;
    esac
}

# Check for command line arguments
if [ $# -eq 0 ]; then
    main_menu
else
    case $1 in
        "start")
            check_docker
            check_env_file
            build_and_start
            ;;
        "logs")
            show_logs
            ;;
        "stop")
            stop_containers
            ;;
        "restart")
            restart_containers
            ;;
        "status")
            show_status
            ;;
        "cleanup")
            cleanup
            ;;
        *)
            print_error "Usage: $0 [start|logs|stop|restart|status|cleanup]"
            exit 1
            ;;
    esac
fi
