.PHONY: test dev demo

test:
	docker compose run --rm test

dev:
	docker compose run --rm dev

demo:
	docker compose run --rm dev sh -lc "bash scripts/demo_drift.sh"
