#!/bin/sh
#
# Proveeix a git les credencials d'HTTPS per a GitHub llegint `GITHUB_PAT` de
# `.env`. git crida aquest script quan necessita usuari o contrasenya, i li
# passa el text de la pregunta com a primer argument.
#
# Aquest fitxer NO conté cap secret: el token viu només a `.env`, que està
# ignorat per git. Per revocar l'accés n'hi ha prou d'esborrar el token de
# `.env` i invalidar-lo a GitHub.
#
# Queda connectat amb:
#   git config --local core.askPass "$(pwd)/scripts/git-askpass.sh"
#
# Per desfer-ho:
#   git config --local --unset core.askPass
#   git remote set-url origin git@github.com:rlopezmart/truc-app.git

set -eu

env_file="$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)/.env"

if [ ! -f "$env_file" ]; then
    echo "git-askpass: no s'ha trobat $env_file" >&2
    exit 1
fi

# shellcheck disable=SC1090
set -a
. "$env_file"
set +a

if [ -z "${GITHUB_PAT:-}" ]; then
    echo "git-askpass: GITHUB_PAT no està definit a $env_file" >&2
    exit 1
fi

case "$1" in
    Username*) echo "x-access-token" ;;
    Password*) echo "$GITHUB_PAT" ;;
    *)
        echo "git-askpass: pregunta no reconeguda: $1" >&2
        exit 1
        ;;
esac
