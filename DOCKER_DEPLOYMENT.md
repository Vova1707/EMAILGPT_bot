# Docker Deployment Guide

## Overview
This guide shows how to deploy the AI Telegram Bot using Docker containers for production use.

## Prerequisites

### Required Software
- **Docker** (version 20.10+)
- **Docker Compose** (version 2.0+)

### Installation
```bash
# Ubuntu/Debian
sudo apt update
sudo apt install docker.io docker-compose-plugin

# macOS (using Homebrew)
brew install docker docker-compose

# Windows
# Download Docker Desktop from https://www.docker.com/products/docker-desktop
```

## Quick Start

### 1. Prepare Environment
```bash
# Clone or navigate to the bot directory
cd ai_telegram_bot

# Copy your .env file (or create it)
cp .env.example .env
# Edit .env with your credentials
```

### 2. Deploy with Docker Script
```bash
# Interactive menu
./docker-deploy.sh

# Or direct commands
./docker-deploy.sh start    # Build and start
./docker-deploy.sh logs     # Show logs
./docker-deploy.sh status   # Check status
./docker-deploy.sh stop     # Stop containers
```

### 3. Manual Docker Commands
```bash
# Build and start
docker-compose up -d --build

# View logs
docker-compose logs -f ai-telegram-bot

# Check status
docker-compose ps

# Stop
docker-compose down
```

## Configuration

### Environment Variables (.env)
```bash
# Required
TELEGRAM_BOT_TOKEN=your_bot_token
GIGACHAT_CLIENT_ID=your_client_id
GIGACHAT_AUTH_KEY=your_auth_key

# Optional
GIGACHAT_SCOPE=GIGACHAT_API_PERS
GIGACHAT_VERIFY_SSL_CERTS=false
```

### Email Configuration
```bash
# Create email_config.json
{
  "email": {
    "server": "imap.gmail.com",
    "port": 993,
    "username": "your_email@gmail.com",
    "password": "your_app_password",
    "use_ssl": true,
    "protocol": "IMAP"
  },
  "filters": {
    "important_senders": ["boss@company.com"],
    "important_subjects": ["urgent", "important"],
    "spam_keywords": ["spam", "advertisement"],
    "only_unread": true
  }
}
```

## Docker Compose Services

### Main Bot Service
```yaml
ai-telegram-bot:
  build: .
  restart: unless-stopped
  environment:
    - PYTHONUNBUFFERED=1
  env_file:
    - .env
  volumes:
    - ./data:/app/data
    - ./email_config.json:/app/email_config.json:ro
    - ./logs:/app/logs
```

### Redis Service (Optional)
```yaml
redis:
  image: redis:7-alpine
  restart: unless-stopped
  volumes:
    - redis-data:/data
  command: redis-server --appendonly yes
```

## Volumes and Persistence

### Data Directory Structure
```
ai_telegram_bot/
|-- data/           # Bot data and cache
|-- logs/           # Application logs
|-- email_config.json  # Email configuration
|-- .env            # Environment variables
```

### Volume Mounts
- `./data:/app/data` - Persistent bot data
- `./logs:/app/logs` - Log files
- `./email_config.json:/app/email_config.json:ro` - Email config (read-only)

## Health Monitoring

### Health Checks
```bash
# Check container health
docker-compose ps

# View health check logs
docker inspect ai-telegram-bot | grep Health -A 10

# Manual health check
docker-compose exec ai-telegram-bot python3 -c "import os; print('OK')"
```

### Log Monitoring
```bash
# Real-time logs
docker-compose logs -f ai-telegram-bot

# Last 100 lines
docker-compose logs --tail=100 ai-telegram-bot

# Error logs only
docker-compose logs ai-telegram-bot | grep ERROR
```

## Troubleshooting

### Common Issues

#### 1. Container Won't Start
```bash
# Check logs
docker-compose logs ai-telegram-bot

# Common causes:
# - Missing .env file
# - Incorrect credentials
# - Port conflicts
```

#### 2. Permission Issues
```bash
# Fix volume permissions
sudo chown -R 1000:1000 data logs
```

#### 3. Out of Memory
```bash
# Check resource usage
docker stats

# Add memory limit to docker-compose.yml
deploy:
  resources:
    limits:
      memory: 512M
```

#### 4. Network Issues
```bash
# Check network
docker network ls
docker network inspect ai_telegram_bot_bot-network

# Recreate network
docker-compose down
docker network prune
docker-compose up -d
```

### Recovery Commands
```bash
# Full reset
docker-compose down -v
docker system prune -f
docker-compose up -d --build

# Backup data before reset
docker cp ai-telegram-bot:/app/data ./backup_data
```

## Production Best Practices

### Security
1. **Use read-only mounts** for configuration files
2. **Run as non-root user** (already configured)
3. **Limit container capabilities**
4. **Use secrets management** for sensitive data

```yaml
# Enhanced security in docker-compose.yml
security_opt:
  - no-new-privileges:true
read_only: true
tmpfs:
  - /tmp
```

### Performance
1. **Set resource limits**
2. **Use Redis for caching**
3. **Optimize image size**
4. **Monitor resource usage**

```yaml
# Resource limits
deploy:
  resources:
    limits:
      memory: 512M
      cpus: '0.5'
    reservations:
      memory: 256M
```

### Backup Strategy
```bash
# Automated backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
docker run --rm -v ai_telegram_bot_data:/data -v $(pwd):/backup \
  alpine tar czf /backup/data_backup_$DATE.tar.gz -C /data .
```

## Scaling

### Multiple Instances
```yaml
# docker-compose.yml
services:
  ai-telegram-bot:
    build: .
    deploy:
      replicas: 3
    environment:
      - INSTANCE_ID={{.Task.Slot}}
```

### Load Balancing
- Use nginx or traefik for HTTP services
- Telegram doesn't need load balancing (webhook mode)
- For polling mode, use Redis for coordination

## Monitoring

### Metrics Collection
```yaml
# Add Prometheus monitoring
prometheus:
  image: prom/prometheus
  ports:
    - "9090:9090"
  volumes:
    - ./prometheus.yml:/etc/prometheus/prometheus.yml
```

### Alerting
```yaml
# Add Grafana for dashboards
grafana:
  image: grafana/grafana
  ports:
    - "3000:3000"
  environment:
    - GF_SECURITY_ADMIN_PASSWORD=admin
```

## Updates and Maintenance

### Updating the Bot
```bash
# Pull latest code
git pull

# Rebuild and restart
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Scheduled Maintenance
```bash
# Add to crontab
0 2 * * * cd /path/to/bot && ./docker-deploy.sh restart
```

## Support

### Getting Help
```bash
# Check container status
./docker-deploy.sh status

# View logs
./docker-deploy.sh logs

# Full reset if needed
./docker-deploy.sh cleanup
```

### Debug Mode
```bash
# Run with debug logging
docker-compose run --rm ai-telegram-bot python3 main.py --debug
```

**Your AI Telegram Bot is now running in Docker!**
