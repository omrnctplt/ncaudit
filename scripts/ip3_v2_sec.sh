# İP3 v2: durdurma ölçütü düzeltmesinden sonra λ/mod seçiminin yinelenmesi (aynı prosedür: yalnız train, eşitlikte en küçük λ)
export PYTHONIOENCODING=utf-8
PY=./.venv/Scripts/python.exe
L="0.0 0.1 1.0"
$PY -X utf8 scripts/ip3_ceza_sec.py --yaml configs/datasets/unsw_nb15.yaml --model results/ip2/models/mlp_unsw_seed42.pt --seviye K_generic --lambdalar $L --guvenli-tohumlar 1 2 3 4 5 6 7 8 9 10 --deney-val 0.1428571 --out results/ip3/v2_guvenli_K_generic
$PY -X utf8 scripts/ip3_ceza_sec.py --yaml configs/datasets/unsw_nb15.yaml --model results/ip2/models/mlp_unsw_seed42.pt --seviye K_generic_onarimli --lambdalar $L --guvenli-tohumlar 1 2 3 4 5 6 7 8 9 10 --deney-val 0.1428571 --out results/ip3/v2_guvenli_K_generic_onarimli
$PY -X utf8 scripts/ip3_ceza_sec.py --yaml configs/datasets/ctu13_neris.yaml --model results/ip2/models/mlp_ctu13_neris_seed42.pt --seviye K_generic --lambdalar $L --n 3000 --out results/ip3/v2_K_generic
$PY -X utf8 scripts/ip3_ceza_sec.py --yaml configs/datasets/ctu13_neris.yaml --model results/ip2/models/mlp_ctu13_neris_seed42.pt --seviye K_generic_kod --lambdalar $L --n 1000 --out results/ip3/v2_K_generic_kod
$PY -X utf8 scripts/ip3_ceza_sec.py --yaml configs/datasets/ctu13_neris.yaml --model results/ip2/models/mlp_ctu13_neris_seed42.pt --seviye K_generic_onarimli --lambdalar $L --n 1000 --out results/ip3/v2_K_generic_onarimli
echo V2_SECIM_BITTI
