FROM ghcr.io/karakeep-app/karakeep@sha256:b6edd18580d4db13093fcddc6cd1fafc9787524a265c4060352f34c91ca8c9d2
COPY container/entry.mjs container/config.mjs /opt/karakeep-buckyos/
ENTRYPOINT ["node", "--disable-warning=ExperimentalWarning", "/opt/karakeep-buckyos/entry.mjs"]
