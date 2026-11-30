#!/bin/bash
# Deploy aus Cloud Shell: bash tools/deploy.sh [functions|rules|alles]
cd ~/fs && git checkout -q main && git pull -q && git log --oneline -1
was=${1:-functions}
case "$was" in
  rules) ziel="firestore:rules" ;;
  alles) ziel="firestore:rules,functions" ;;
  *) ziel="functions" ;;
esac
if [[ "$ziel" == *functions* ]]; then (cd functions && npm ci --silent 2>&1 | tail -2); fi
npx -y firebase-tools@latest deploy --only "$ziel" --project projekt-fs --force --non-interactive 2>&1 | grep -E 'Deploy complete|Error|rror:|released rules' | tail -8
echo FERTIG-DEPLOY
