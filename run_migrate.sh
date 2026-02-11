#!/bin/bash
# Script helper per eseguire la migrazione

cd "$(dirname "$0")"
source venv/bin/activate

echo "🚀 Avvio migrazione Notion..."
echo ""
echo "Nota: Lo script può richiedere diversi minuti se ci sono molte pagine."
echo "      Vedrai l'output in tempo reale qui sotto."
echo ""
echo "Premi Ctrl+C per interrompere se necessario."
echo ""
echo "----------------------------------------"
echo ""

python3 migrate.py

