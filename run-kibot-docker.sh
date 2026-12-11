#!/bin/bash
USER_ID=$(id -u)
GROUP_ID=$(id -g)
rm -rf $(pwd)/release
docker run \
	-u $USER_ID:$GROUP_ID \
	--rm \
        -e HOME=/tmp \
        --workdir /project \
	-it \
	-v $(pwd):/project \
	ghcr.io/inti-cmnb/kicad10_auto_full:1.9.0-6_k10.0.4_d13.2_b4.2.4LTS kibot -c .kibot.yaml -b hw-charger.kicad_pcb -e hw-charger.kicad_sch
