.PHONY: bootstrap doctor download-steam discover-game inspect-game prepare-game deps native android apk test smoke install logs
bootstrap:
	./scripts/bootstrap-macos.sh
doctor:
	./scripts/doctor.sh
download-steam:
	./scripts/download-steam.sh --session
discover-game:
	python3 scripts/game_data.py discover
inspect-game:
	@test -n "$(GAME_ROOT)" -a -n "$(REPORT)" || { echo 'Set GAME_ROOT and REPORT (private paths)'; exit 2; }
	python3 scripts/inspect-game.py "$(GAME_ROOT)" --output "$(REPORT)"
prepare-game:
	@test -n "$(GAME_ROOT)" -a -n "$(DESTINATION)" || { echo 'Set GAME_ROOT and DESTINATION (private paths)'; exit 2; }
	python3 scripts/prepare-game.py --source "$(GAME_ROOT)" --destination "$(DESTINATION)"
deps:
	./scripts/build-dependencies.sh
native:
	./scripts/build-native.sh
android:
	./scripts/build-android.sh
apk:
	./scripts/package-apk.sh
test:
	./scripts/run-tests.sh
smoke:
	./scripts/toolchain-smoke.sh
install:
	./scripts/install-device.sh "$(APK)"
logs:
	./scripts/collect-logs.sh
