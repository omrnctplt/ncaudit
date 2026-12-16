# İP6 analiz — eski_durdurma

| test | hipotez | n_etkin | p | p_holm | anlamlı | HL [%95 GA] | r_rb | işaret +/0/− |
|---|---|---|---|---|---|---|---|---|
| T1(UNSW,MLP) | K1 > K_generic | 10 | 0.00098 | 0.00781 | evet | 14.37 [11.20, 16.05] | 1.00 | 10/0/0 |
| T2(UNSW,MLP) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 16.12 [9.95, 20.98] | 1.00 | 10/0/0 |
| T1(UNSW,CNN) | K1 > K_generic | 10 | 0.00098 | 0.00781 | evet | 16.76 [12.58, 20.13] | 1.00 | 10/0/0 |
| T2(UNSW,CNN) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 6.20 [3.49, 9.49] | 1.00 | 10/0/0 |
| T1(CTU,MLP) | K1 > K_generic | 10 | 0.00098 | 0.00781 | evet | 1.92 [0.77, 3.06] | 1.00 | 10/0/0 |
| T2(CTU,MLP) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 97.71 [96.68, 98.73] | 1.00 | 10/0/0 |
| T1(CTU,CNN) | K1 > K_generic | 9 | 0.00195 | 0.00781 | evet | 48.70 [7.98, 92.12] | 1.00 | 9/1/0 |
| T2(CTU,CNN) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 49.67 [7.38, 90.35] | 1.00 | 10/0/0 |

Modeller arası tutarlılık (4 testin 4'ü anlamlı): {'UNSW': True, 'CTU': True}
K0 maskelerinin diğer seviyelere toplam katkısı: 0 örnek (360 anahtar)