
# aie-agenticai
MVP/prototype for showcasing the benefits of using agentic AI workflows for AIE

## Prerequisites

- [Docker](https://www.docker.com/products/docker-desktop/) (required for running all services)
- [Node.js](https://nodejs.org/) (for local frontend development, optional if using Docker)
- Python Flask
- [NVIDIA Developer Account](https://developer.nvidia.com/) (to obtain an API key for NVIDIA services)

## Setup Instructions

### 1. Clone the Repository

```bash
git clone https://github.com/JeungHongTay/aie-agenticai.git
cd aie-agenticai
```

you may notice that i have 3 branches - single source of truth - just use main the others were for development and testing that are unstable versions

### 2. Get NVIDIA API Key

- Sign up or log in at [NVIDIA Developer Portal](https://developer.nvidia.com/)
- Go to API Keys and create a new key
- Copy your API key

### 3. Configure Environment Variables

- Create a `.env` file in the project root (if not present):

```env
NVIDIA_API_KEY=your_nvidia_api_key_here
```

> **Note:** The `.env` file is required for the LLM and VLM services to access NVIDIA APIs. You can use the sample.env file i created for reference to create your own env file. 

### 4. Build and Run All Services (Recommended)

Use Docker Compose to build and start all backend, frontend, and service containers:

```bash
docker compose up --build
```

This will start the following services:
- **backend** (Flask API, port 8000)
- **frontend** (Next.js app, port 3000)
- **llm** (Language Model API, port 9200)
- **vlm** (Vision-Language Model API, port 9000)
- **supplier_master** (Supplier data API, port 9100)

### 5. Access the Application

- Frontend: [http://localhost:3000](http://localhost:3000)
- Backend API: [http://localhost:8000](http://localhost:8000)

### 6. Development (Optional)

#### Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

#### Backend (Flask)
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
python src/app/main.py
# Open http://localhost:8000
```

#### Services (llm, vlm, supplier_master)
Each service has its own requirements.txt and Dockerfile. You can run them individually if needed.

## Notes

- Ensure your `.env` file is **never** committed to version control.
- If you need to update dependencies, edit the respective `requirements.txt` (Python) or `package.json` (Node.js) and rebuild the containers.
- For NVIDIA API access, your key must have the correct permissions for the models/services you intend to use.

## Troubleshooting

- If you see errors related to NVIDIA API, double-check your API key in the `.env` file.
- If ports are already in use, stop other services or change the ports in `docker-compose.yml`.
- For Windows users, ensure Docker Desktop is running and WSL2 is enabled if required.

