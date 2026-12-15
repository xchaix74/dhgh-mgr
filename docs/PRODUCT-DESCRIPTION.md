# gh-dh-issues - Product Description

## 15/12/2026 08:30:00 MYT (Tuesday) - Projek Bermula
- Nama projek: gh-dh-issues
- Lokasi: /opt/04-my-apps/gh-dh-issues
- Tujuan: Kumpul semua maklumbalas pengguna dari GitHub (GH) dan Docker Hub (DH) dalam 1 reporting, supaya tidak perlu buka satu-satu repo.
- Masalah asal: Pemilik ada banyak repo, tiada masa nak baca issues / komen / teguran satu-satu.
- Cara guna: CLI dalam Docker + Python, bukan bash script biasa.
- Output: Fail reporting MD, susun ikut GH/DH > repo > datetime, nombor 1,2,3...N, simpan ayat asal pengguna.

## 15/12/2026 08:30:00 MYT (Tuesday) - Beza GH Dan DH
- GH: Ada Issues + Issue Comments + PR Comments + Discussions. Ini sumber utama maklumbalas.
- DH: Tiada Issues. Yang ada cuma komen repo + star + pull count. Jadi untuk DH hanya tarik apa yang API DH benarkan.
- Kesimpulan: Reporting tetap gabung GH + DH, tapi bahagian DH akan lebih ringkas sebab DH tiada sistem Issues.

## 15/12/2026 08:30:00 MYT (Tuesday) - Config Dalam YAML Sahaja
- Keputusan pemilik: Credential TIDAK disorok dalam hidden files seperti .env.
- Semua credential letak dalam config.yaml sahaja, senang nampak, senang isi.
- Fail config: /opt/04-my-apps/gh-dh-issues/config.yaml
- Isi dalam config: github_username, dockerhub_username, GitHub token, dockerhub token, api_base, apa yang nak ditarik, max_repo, output folder, format.
- Amaran: config.yaml ada token, JANGAN push ke GitHub. Kena masuk .gitignore nanti.
- Status token pada 15/12/2026 pagi: Token GH dan token DH baru sudah diisikan oleh pemilik dalam config.yaml di node1 sahaja, tidak dipaste dalam chat.

## 15/12/2026 08:30:00 MYT (Tuesday) - Insiden Token DH Bocor
- Punca: Arahan awal suruh run `cat ~/.docker/config.json` untuk check login DH.
- Kesan: Isi fail tu termasuk 3 token DH telah terpapar dalam chat.
- Token yang rosak: Token DH sahaja - login DH, access-token DH, refresh-token DH.
- Token yang TIDAK rosak: Token GH, sebab `gh` CLI memang tiada di node1 dan tiada token GH dipaparkan.
- Tindakan: Revoke 2 token DH lama di Docker Hub, buat token baru, kekalkan 1 token baru sahaja.
- Tindakan di node1: `docker logout` lepas tu `docker login -u xchaix74` dengan token baru, hasil Login Succeeded.
- Pengajaran: Jangan suruh `cat` fail yang ada token / credential dalam chat.

## 15/12/2026 08:30:00 MYT (Tuesday) - Langkah 1 Hingga 6 Siap
- Langkah 1: config.yaml siap, project gh-dh-issues 1.0.0, user xchaix74 untuk GH dan DH.
- Langkah 2: Dockerfile siap, FROM python:3.12-slim, ENTRYPOINT python -m app.cli.
- Langkah 3: requirements.txt siap, requests 2.32.3, pyyaml 6.0.2.
- Langkah 4: app/cli.py siap, command list / fetch / report, token dimask dalam output list.
- Langkah 5: scripts/dev.sh siap, CONFIG sahaja boleh ubah, install build image gh-dh-issues:1.0.0 dan latest.
- Langkah 6: Test install PASS, BUILD DONE, DONE - list config OK, INSTALL DONE.

## 15/12/2026 08:45:00 MYT (Tuesday) - Masuk DC4
- Fail DC: /opt/04-my-apps/docker-compose.yml
- Service ditambah: gh-dh-issues, di hujung services, selepas lfs, line 706.
- Format: Ikut DC4 15 KEY Tier 2, turutan tetap, profiles ondemand, restart no.
- Image: gh-dh-issues:1.0.0, build context /opt/04-my-apps/gh-dh-issues, dockerfile Dockerfile.
- Port: Tiada, ports [] sebab CLI bukan web app, tiada server hidup 24 jam.
- T&S: Semua labels sablier + traefik dikomen OFF pada mulanya, sebab service tiada port.
- Command: tail -f /dev/null, supaya kalau up untuk debug dia tidak terus mati.
- Volumes: /opt/04-my-apps/gh-dh-issues:/app dan /opt/04-my-apps/gh-dh-issues/output:/app/output.

## 15/12/2026 09:00:00 MYT (Tuesday) - Fix DC4 Labels Dengan yq
- Masalah: `docker compose config -q` gagal, error `services.gh-dh-issues.labels must be a mapping`.
- Punca: Semua labels dikomen, jadi labels jadi null, Docker Compose tidak terima.
- Fix: Guna yq, `yq -i '.services."gh-dh-issues".labels = []'`.
- Hasil: `yq '.services.gh-dh-issues.labels'` keluar `[]`, `docker compose config -q` keluar `DC4 VALID`.
- SOP update: Edit DC selepas ini guna yq, bukan cat append.

### Config Template
- config.yaml-template matches production config.yaml structure 100% except the optional accounts: block.
- Template token values are placeholders only: PASTE_TOKEN_HERE, PASTE_GH_TOKEN_HERE, PASTE_DH_TOKEN_HERE.
- Usage: cp config.yaml-template config.yaml, then fill real tokens in config.yaml only.
- config.yaml is in .gitignore and must never be committed. config.yaml-template is safe to commit.

### Account CLI
- ./issues account list - list accounts, token values hidden, shows length only.
- ./issues account add -s gh/dh --name <name> [--token <token>] - add or update account in accounts: block. Omit --token to be prompted without echo.
- ./issues account remove -s gh/dh --name <name> - remove account from accounts: block only.
- Legacy single-account mode still works when accounts: block is absent or empty.

### Health / Status
- ./issues health and ./issues status are the same check.
- Checks: config file exists, token presence + length, output folder writable, GH API reachable + repo count, DH API reachable + repo count.
- Output ends with STATUS: HEALTHY or STATUS: UNHEALTHY.

### Dev.sh + CG
- ./scripts/dev.sh install decides CG_AVAILABLE once at start and locks it. CG_URL default http://127.0.0.1:8440, health path /health, both override via env.
- If CG is available, best-effort pre-fetch via tools/cg-fetch.py. If CG is down or tool missing, fall back to internet. Build passes in both cases.
- dev.sh does: capture old image -> build -> prune dangling + builder -> test list + account list + health.

### Config Files
- config.yaml - real config, in .gitignore, never commit.
- config.yaml-template - blank form with PASTE_... placeholders, matches production structure, safe to commit.
- config.yaml-example - filled mockup with ExampleMockup... fake tokens, 2 accounts per source, copy-paste friendly, safe to commit.
