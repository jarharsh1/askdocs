.PHONY: install run test lint fmt bundle-size compose-up compose-down docker-build k8s-apply k8s-delete helm-install helm-uninstall ingest query

install:  ## create venv and install dev dependencies
	python -m venv .venv && . .venv/bin/activate && pip install -r requirements-dev.txt

run:  ## run the API + web UI locally (http://localhost:8000)
	uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

test:  ## run the test suite
	pytest

lint:  ## lint with ruff
	ruff check .

fmt:  ## format with ruff
	ruff format .

bundle-size:  ## size of the Vercel serverless bundle (limit 250 MB)
	rm -rf /tmp/askdocs-bundle && pip install -q --target /tmp/askdocs-bundle -r requirements.txt && du -sh /tmp/askdocs-bundle

compose-up:  ## run app + qdrant with docker compose
	docker compose up --build

compose-down:  ## stop and remove compose stack
	docker compose down -v

docker-build:  ## build the docker image
	docker build -f docker/Dockerfile -t askdocs:local .

k8s-apply:  ## apply kubernetes manifests
	kubectl apply -k deploy/k8s

k8s-delete:  ## delete kubernetes resources
	kubectl delete -k deploy/k8s

helm-install:  ## install/upgrade the helm chart
	helm upgrade --install askdocs deploy/helm/askdocs -n askdocs --create-namespace

helm-uninstall:  ## uninstall the helm release
	helm uninstall askdocs -n askdocs

ingest:  ## trigger ingestion (server must be running)
	curl -s -X POST localhost:8000/ingest | python -m json.tool

query:  ## ask a question, e.g. make query Q="What is RAG?"
	curl -s -X POST localhost:8000/query -H 'content-type: application/json' -d '{"question":"$(Q)"}' | python -m json.tool
