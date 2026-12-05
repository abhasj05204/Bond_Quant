PYTHON ?= python
export PYTHONPATH := src

.PHONY: run validate cashflows price test docker
run:
	$(PYTHON) -m bondquant smoke --input data/samples/engine.json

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

test:
	$(PYTHON) -m unittest discover -s tests -v

docker:
	docker build -t bondquant:local .
	docker run --rm bondquant:local
