FROM nodered/node-red:latest

# Palettes nécessaires (versions figées pour un build reproductible)
RUN npm install --no-audit --no-fund --omit=dev \
    node-red-node-mysql@3.0.4 \
    @flowfuse/node-red-dashboard@1.38.0

USER root
# Les flows, la configuration et les scripts sont copiés HORS de /data : /data est un
# volume, donc un COPY dans /data ne serait appliqué qu'au tout premier démarrage.
COPY --chown=node-red:node-red flows.json    /usr/src/node-red/flows.default.json
COPY --chown=node-red:node-red settings.js   /usr/src/node-red/settings.default.js
COPY --chown=node-red:node-red gen-creds.js  /usr/src/node-red/gen-creds.js
COPY --chown=node-red:node-red start.sh      /usr/src/node-red/start.sh
RUN chmod +x /usr/src/node-red/start.sh
USER node-red

ENTRYPOINT ["/usr/src/node-red/start.sh"]
CMD ["npm", "--no-update-notifier", "--no-fund", "start", "--cache", "/data/.npm", "--", "--userDir", "/data"]
