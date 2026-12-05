PYTHON ?= python
export PYTHONPATH := src

.PHONY: run validate cashflows price curve risk demand batch test docker api api-test api-docker
run: price demand

validate:
	$(PYTHON) -m bondquant validate --input data/samples/fixed_rate.json
	$(PYTHON) -m bondquant validate --input data/samples/zero_coupon.json
	$(PYTHON) -m bondquant validate --input data/samples/irregular_coupon.json

cashflows:
	$(PYTHON) -m bondquant cashflows --input data/samples/fixed_rate.json
	$(PYTHON) -m bondquant cashflows --input data/samples/zero_coupon.json
	$(PYTHON) -m bondquant cashflows --input data/samples/irregular_coupon.json

price:
	$(PYTHON) -m bondquant price --input data/samples/fixed_rate.json
	$(PYTHON) -m bondquant price --input data/samples/irregular_coupon.json
	$(PYTHON) -m bondquant price --input data/samples/zero_coupon_yield.json
	$(PYTHON) -m bondquant price --input data/samples/zero_coupon.json
	$(PYTHON) -m bondquant price --input data/samples/fixed_rate_curve.json

curve:
	$(PYTHON) -m bondquant curve --input data/market/synthetic_inr.json

risk:
	$(PYTHON) -m bondquant risk --input data/samples/fixed_rate.json
	$(PYTHON) -m bondquant risk --input data/samples/fixed_rate_curve.json
	$(PYTHON) -m bondquant scenarios --input data/samples/fixed_rate.json

demand:
	$(PYTHON) -m bondquant demand --input data/samples/demand.json --bond-request data/samples/fixed_rate.json

batch:
	$(PYTHON) -m bondquant batch --input data/samples/batch.json --workers 2

test:
	$(PYTHON) -m unittest discover -s tests -v

docker:
	docker build -t bondquant:local .
	docker run --rm bondquant:local

api:
	$(PYTHON) -m uvicorn bondquant.api:app --host 127.0.0.1 --port 8000

api-test:
	$(PYTHON) -m unittest tests.unit.test_api -v

api-docker:
	docker build -f Dockerfile.api -t bondquant-api:local .
	docker run --rm -p 8000:8000 bondquant-api:local
