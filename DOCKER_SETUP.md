# Docker Setup for OnlyOffice Integration

**Required for**: Phase 3 - OnlyOffice inline editor

---

## 🐳 Install Docker Desktop (MacOS)

### Option 1: Homebrew (Recommended)
```bash
# Install Docker Desktop via Homebrew
brew install --cask docker

# Open Docker Desktop (first time)
open /Applications/Docker.app

# Wait for Docker to start (you'll see Docker icon in menu bar)
```

### Option 2: Manual Download
1. Go to: https://www.docker.com/products/docker-desktop/
2. Download Docker Desktop for Mac
3. Install the .dmg file
4. Open Docker Desktop from Applications
5. Wait for Docker to start

---

## ✅ Verify Installation

```bash
# Check Docker is running
docker --version
# Expected: Docker version 24.x.x or higher

# Check Docker Compose
docker-compose --version
# Expected: Docker Compose version v2.x.x or higher

# Test Docker is working
docker run hello-world
# Should download and run a test container
```

---

## 🚀 Start OnlyOffice Server

Once Docker is installed:

```bash
# Navigate to project root
cd "/Users/sidharthraj/Gaiytri projects/SkillMap"

# Start OnlyOffice container
docker-compose up -d

# Check container status
docker-compose ps
# Should show: skillmap-onlyoffice running on 0.0.0.0:8080->80/tcp

# Wait for OnlyOffice to fully start (takes 1-2 minutes)
# Watch logs:
docker-compose logs -f onlyoffice

# When you see "Document Server is running", it's ready!
```

---

## 🧪 Test OnlyOffice is Running

```bash
# Test the welcome page
curl http://localhost:8080/welcome

# Or open in browser:
open http://localhost:8080/welcome
```

**Expected**: HTML page showing "ONLYOFFICE Document Server"

---

## 🛑 Stop OnlyOffice (When Needed)

```bash
# Stop container (keeps data)
docker-compose stop

# Stop and remove container (keeps data volumes)
docker-compose down

# Stop and remove everything including data
docker-compose down -v
```

---

## 📊 Useful Commands

```bash
# View running containers
docker ps

# View OnlyOffice logs
docker-compose logs onlyoffice

# Follow logs in real-time
docker-compose logs -f onlyoffice

# Restart OnlyOffice
docker-compose restart onlyoffice

# Check OnlyOffice health
docker-compose ps
# Look for "healthy" status
```

---

## ⚠️ Troubleshooting

### Port 8080 already in use
```bash
# Find what's using port 8080
lsof -i :8080

# Kill the process or change port in docker-compose.yml:
# ports:
#   - "8081:80"  # Use 8081 instead
```

### Container won't start
```bash
# Check logs for errors
docker-compose logs onlyoffice

# Remove and recreate
docker-compose down -v
docker-compose up -d
```

### OnlyOffice not responding
```bash
# Check if container is running
docker ps

# If not running, check logs
docker-compose logs onlyoffice

# Restart
docker-compose restart onlyoffice
```

---

## 📝 Next Steps

After Docker + OnlyOffice are running:
1. ✅ Docker installed and running
2. ✅ OnlyOffice container started
3. ✅ OnlyOffice accessible at http://localhost:8080
4. ➡️ Proceed to Phase 3 backend integration

---

**Once you've installed Docker, let me know and we'll continue with Phase 3!** 🚀
