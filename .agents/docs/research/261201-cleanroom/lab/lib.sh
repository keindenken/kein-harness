T=$(cd "$(dirname "$0")" && pwd -P); cd $T; P=$T/home/work/proj; R=$P/room
rep(){ printf '%-18s ' $1; if [ ! -f log/$1/001.json ]; then echo "NO REQUEST: $(head -c 300 log/$1/err.txt) $(grep -o '"result":"[^"]*"' log/$1/out.jsonl|head -1)"; return; fi; L=$(cat log/$1/0*.json | grep -oh "CTX_[A-Z_]*" | sort -u); echo "$(echo "$L" | grep -c .): $(echo $L | sed 's/CTX_//g')"; }
