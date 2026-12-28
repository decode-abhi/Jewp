# Run
cp .env.example .env
docker compose up -d
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python seed.py
uvicorn app:app --host 0.0.0.0 --port 8000

## Real photos (run once, before seed.py)
python fetch_images.py
Then commit uploads/ and catalog.json.
