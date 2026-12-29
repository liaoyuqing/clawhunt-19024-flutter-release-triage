.PHONY: test analyze build-debug build-release verify baseline clean

test:
	cd app && flutter test --reporter compact

analyze:
	cd app && flutter analyze

build-debug:
	bash ci/build.sh debug

build-release:
	bash ci/build.sh release

baseline:
	python verifier/verify.py

verify:
	python verifier/verify.py

clean:
	rm -rf app/build app/.dart_tool
