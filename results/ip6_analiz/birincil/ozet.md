# İP6 analiz — birincil

| test | hipotez | n_etkin | p | p_holm | anlamlı | HL [%95 GA] | r_rb | işaret +/0/− |
|---|---|---|---|---|---|---|---|---|
| T1(UNSW,MLP) | K1 > K_generic | 10 | 0.00098 | 0.00781 | evet | 12.08 [9.04, 13.81] | 1.00 | 10/0/0 |
| T2(UNSW,MLP) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 19.43 [12.88, 24.41] | 1.00 | 10/0/0 |
| T1(UNSW,CNN) | K1 > K_generic | 10 | 0.00098 | 0.00781 | evet | 14.38 [10.94, 17.18] | 1.00 | 10/0/0 |
| T2(UNSW,CNN) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 8.83 [5.73, 12.49] | 1.00 | 10/0/0 |
| T1(CTU,MLP) | K1 > K_generic | 6 | 0.01562 | 0.01562 | evet | 0.38 [0.00, 2.42] | 1.00 | 6/4/0 |
| T2(CTU,MLP) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 99.36 [97.45, 99.62] | 1.00 | 10/0/0 |
| T1(CTU,CNN) | K1 > K_generic | 8 | 0.00391 | 0.00781 | evet | 46.73 [3.40, 90.62] | 1.00 | 8/2/0 |
| T2(CTU,CNN) | K_generic > K2 | 10 | 0.00098 | 0.00781 | evet | 52.06 [8.88, 93.36] | 1.00 | 10/0/0 |

Modeller arası tutarlılık (4 testin 4'ü anlamlı): {'UNSW': True, 'CTU': True}
K0 maskelerinin diğer seviyelere toplam katkısı: 0 örnek (360 anahtar)