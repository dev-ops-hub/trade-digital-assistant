Constitution: v1.0.0 read




Gaps: none. No Q or C open; Status stays `ready`. The checker printed `OK` on the revised text (run on a stdin pipe; no file was created or modified). I changed only TC-1.8 and TC-1.30 (S1-F12, round 3); all IDs are kept.

- TC-1.8: the negative `-P` grep is now `grep -nF -e ' -P '`, a standalone flag with a space on each side. It no longer matches a combined flag such as `lsof -nP -iTCP:8000`. The other fixed-string greps use `-nF`. The `0.0.0.0` grep is now `grep -nE -e '0\.0\.0\.0'` with the dots escaped. The step says the script's own port check must not use a standalone `-P`, so no line is excluded. The Expected column adds "including on the port-check line".
- TC-1.30 (b) and (d): before `start.sh`, the test reads `docker inspect -f '{{.State.Status}}' trade-digital-assistant` and asserts `created` or `running`. If it is already `exited`, the round is inconclusive: remove the container and repeat, never count it as a pass. `start.sh` is run straight after the check. A timing-limit note says the check proves only the state just before the call. Expected adds "(b) and (d): the status read just before `start.sh` is `created` or `running`".

Decisions: none