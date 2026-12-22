#!/bin/zsh
cd "${0:A:h}" || exit 1
if [[ ! -x .venv/bin/python ]]; then
  echo 'Python 3.14 и окружение .venv не установлены.'
  echo 'Установите Python 3.14, затем выполните:'
  echo 'python3.14 -m venv .venv && .venv/bin/python -m pip install -e .'
  exit 1
fi
exec .venv/bin/python main.py
