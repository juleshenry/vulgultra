<!-- GENERATED FILE: scripts/es_pt_beta.py; do not edit by hand. -->
<!-- source_lects: 36 (es, pt, gl, an, ast, ext, lad, mwl, oc, ca, gsc, fr, wa, pcd, nrf, gallo, frp, lmo, pms, lij, eml, rgn, it, scn, vec, co, ist, dlm, rm, fur, lld, sc, ro, rup, ruo, ruq) -->
<!-- concepts: 213 -->
<!-- candidates_sha256_16: 2ba0f850a14c510a -->
<!-- lexicon_sha256_16: a141a3ff66e6b706 -->
<!-- lexicon_iterations: 499997 -->
<!-- Re-run scripts/run_vulgultra.py or this renderer to refresh. -->
# Vulgultra concept grid — 36 daughter lects

Lexicón de origen mixto: una forma Vulgultra por concepto, elegida
entre candidatos meaning-aligned de las hijas Romance, por rama:

- **ibero:** `es` Spanish, `pt` Portuguese, `gl` Galician, `an` Aragonese, `ast` Asturian, `ext` Extremaduran, `lad` Ladino, `mwl` Mirandese
- **occitano:** `oc` Occitan, `ca` Catalan, `gsc` Gascon
- **oil:** `fr` French, `wa` Walloon, `pcd` Picard, `nrf` Norman, `gallo` Gallo
- **arpitan:** `frp` Franco-Provençal
- **gallo_italian:** `lmo` Lombard, `pms` Piedmontese, `lij` Ligurian, `eml` Emilian, `rgn` Romagnol
- **italo_dalmatian:** `it` Italian, `scn` Sicilian, `vec` Venetan, `co` Corsican, `ist` Istriot, `dlm` Dalmatian
- **rhaeto:** `rm` Romansh, `fur` Friulian, `lld` Ladin
- **sardinian:** `sc` Sardinian
- **eastern:** `ro` Romanian, `rup` Aromanian, `ruo` Istro-Romanian, `ruq` Megleno-Romanian

(36 lects. Latin and English are reserved. ES/PT columns are inspection only.)

## Qué minimiza el SA

Primero se impone el corte legal de σ mínima; dentro de él, el recocido maximiza los segmentos de raíz

$$
E_{root} = -|\Phi_{root}|
E_{morph} = -|\Phi_{root} \cup \Phi_{ending}|
+ 200\sum_e \sigma(e) + 100000\cdot\mathrm{coll} + 2000\cdot\mathrm{viol} + 500\sum_{\mathrm{row}}\max(0,2-d)
$$

| término | peso | qué hace en la práctica |
|---|---:|---|
| **\|Φ_root\|** | −1 | sobre el corte de σ mínima, maximizar los segmentos IPA de las raíces; sin tope |
| σ desinencias | 200 | terminaciones 1σ |
| colisiones | 100000 | duro dentro de una fila |
| fonotáctica | 2000 | resto tras repair |
| distancia desinencias | 500 | dentro de una fila |

Orden: formas legales de σ mínima → maximizar la unión de segmentos IPA observados.

## Veredicto

Frente a **español** y **portugués** (las lenguas de inspección): el mixto tiene **224** sílabas de raíz vs ES 224 y PT 224, con **0** violaciones (ES 0, PT 0).

Frente a **francés**: always-fr suma 224σ con **0** violaciones. El mixto es igual de largo, con 0 violaciones. Italiano suma 224σ (0 viol.).

Calidad del optimizador: greedy-phones Σσ=224 |Φ|=60 E=14940; SA Σσ=224 |Φ|=61 E=14939 (acuerdo con greedy-phones 57/213). El shortest crudo llega a 224σ con 0 violaciones.

Desinencias seleccionadas después de fijar las raíces: tema nominal `lect:an`, tiempos verbales `prs=an/ca/co/ist/an/ist,pst=rm/eml/an/an/sc/an,fut=rm/ca/an/an/grid-inventory/an,subj=rm/gsc/ca/fr/sc/ca,theme_i=rm/ca/an/an/sc/an,theme_a=rm/ca/an/an/sc/an`. Cada tiempo es una fila; el SA de raíces no las mueve.

## Procedencia (raíces SA)

| fuente | raíces | % |
|---|---:|---:|
| `es` | 1 | 0.5% |
| `pt` | 3 | 1.4% |
| `gl` | 5 | 2.3% |
| `an` | 5 | 2.3% |
| `ast` | 1 | 0.5% |
| `ext` | 0 | 0.0% |
| `lad` | 3 | 1.4% |
| `mwl` | 0 | 0.0% |
| `oc` | 4 | 1.9% |
| `ca` | 6 | 2.8% |
| `gsc` | 5 | 2.3% |
| `fr` | 8 | 3.8% |
| `wa` | 18 | 8.5% |
| `pcd` | 12 | 5.6% |
| `nrf` | 7 | 3.3% |
| `gallo` | 8 | 3.8% |
| `frp` | 8 | 3.8% |
| `lmo` | 9 | 4.2% |
| `pms` | 11 | 5.2% |
| `lij` | 7 | 3.3% |
| `eml` | 9 | 4.2% |
| `rgn` | 5 | 2.3% |
| `it` | 0 | 0.0% |
| `scn` | 0 | 0.0% |
| `vec` | 0 | 0.0% |
| `co` | 0 | 0.0% |
| `ist` | 2 | 0.9% |
| `dlm` | 3 | 1.4% |
| `rm` | 5 | 2.3% |
| `fur` | 11 | 5.2% |
| `lld` | 11 | 5.2% |
| `sc` | 1 | 0.5% |
| `ro` | 2 | 0.9% |
| `rup` | 15 | 7.0% |
| `ruo` | 9 | 4.2% |
| `ruq` | 19 | 8.9% |
| **total** | 213 | 100% |

## Totales por política

Las terminaciones de SA se mantienen fijas en las políticas de raíz.
`greedy-phones` es la inicialización voraz por segmentos nuevos; SA recorre el mismo corte de σ mínima.

| política | Σσ raíces | media σ | viol | \|Φ\| | lects (dato) | E_end | E_coll | E_tact | E_dist | E_total |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sa | 224 | 1.05 | 0 | 61 | 30 | 9000 | 0 | 6000 | 0 | 14939 |
| greedy-phones | 224 | 1.05 | 0 | 60 | 24 | 9000 | 0 | 6000 | 0 | 14940 |
| shortest | 224 | 1.05 | 0 | 42 | 22 | 9000 | 0 | 6000 | 0 | 14958 |
| always-es | 224 | 1.05 | 0 | 42 | 23 | 9000 | 0 | 6000 | 0 | 14958 |
| always-pt | 224 | 1.05 | 0 | 45 | 22 | 9000 | 0 | 6000 | 0 | 14955 |
| always-fr | 224 | 1.05 | 0 | 42 | 21 | 9000 | 0 | 6000 | 0 | 14958 |
| always-it | 224 | 1.05 | 0 | 42 | 22 | 9000 | 0 | 6000 | 0 | 14958 |
| always-ca | 224 | 1.05 | 0 | 42 | 22 | 9000 | 0 | 6000 | 0 | 14958 |
| always-ro | 224 | 1.05 | 0 | 45 | 22 | 9000 | 0 | 6000 | 0 | 14955 |
| always-gl | 224 | 1.05 | 0 | 42 | 22 | 9000 | 0 | 6000 | 0 | 14958 |
| always-oc | 224 | 1.05 | 0 | 41 | 23 | 9000 | 0 | 6000 | 0 | 14959 |
| init | 224 | 1.05 | 0 | 61 | 24 | 9000 | 0 | 6000 | 0 | 14940 |

Energía inicial reportada por el CLI Rust: **14940** (comparar con SA E_total = 14939).

## Acuerdo

- Conceptos: **213**
- ES y PT adaptados idénticos: 10/213
- SA = ES (ortografía Vulgultra): 11/213
- SA = PT: 8/213
- SA = FR: 22/213
- SA = IT: 4/213
- SA = shortest (crudo): 49/213
- SA = greedy-phones: 57/213
- SA ≠ greedy-phones: 156/213

## Frases de demostración

Con conjugación y concordancia. Artículo **o/a**. Copula 3sg **e**.
Verbo = tema + la fila de presente elegida. No hay caso: el nombre es la misma palabra como sujeto y como objeto.

### El gato rojo sonríe.

PT: O gato vermelho sorri.

```
Vulgultra  o  ⟨ɟ⟩at  r⟨ʌ⟩s  suri
src    [pt]  [fur]  [eml]  [lld]
es     el/la  gato  rojo  sonreír
pt     o  gato  vermelho  sorrir
σ      5
```

### El perro es grande.

PT: O cão é grande.

```
Vulgultra  o  ka⟨ŋ⟩  e  gr⟨ə̃⟩nd
src    [pt]  [lij]  [pt]  [rgn]
es     el/la  perro  es  grande
pt     o  cão  é  grande
σ      4
```

### El agua es fría.

PT: A água é fria.

```
Vulgultra  a  iau  e  f⟨ʀ⟩⟨ɛ⟩
src    [pt]  [gallo]  [pt]  [frp]
es     el/la  agua  es  frío
pt     a  água  é  frio
σ      4
```

### Yo veo el sol.

PT: Eu vejo o sol.

```
Vulgultra  i  vedo  o  sol
src    [ist]  [rup]  [pt]  [lad]
es     yo  ver  el/la  sol
pt     eu  ver  o  sol
σ      5
```

### La mujer come pescado.

PT: A mulher come peixe.

```
Vulgultra  a  f⟨ɑ⟩m  m⟨ə⟩ka  pax
src    [pt]  [nrf]  [rup]  [dlm]
es     el/la  mujer  comer  pez
pt     a  mulher  comer  peixe
σ      5
```

### El fuego es rojo.

PT: O fogo é vermelho.

```
Vulgultra  o  fi⟨ɔ⟩k  e  r⟨ʌ⟩s
src    [pt]  [oc]  [pt]  [eml]
es     el/la  fuego  es  rojo
pt     o  fogo  é  vermelho
σ      4
```

### Nosotros damos agua.

PT: Nós damos água.

```
Vulgultra  nus  daem  iau
src    [rm]  [gl]  [gallo]
es     nosotros  dar  agua
pt     nós  dar  água
σ      4
```

### El hombre es bueno.

PT: O homem é bom.

```
Vulgultra  o  om  e  bon
src    [pt]  [lld]  [pt]  [fur]
es     el/la  hombre  es  bueno
pt     o  homem  é  bom
σ      4
```

### La noche es negra.

PT: A noite é preta.

```
Vulgultra  a  ni⟨ɛ⟩  e  nera
src    [pt]  [nrf]  [pt]  [lld]
es     el/la  noche  es  negro
pt     a  noite  é  preto
σ      5
```

### Tú oyes el viento.

PT: Tu ouves o vento.

```
Vulgultra  tu  ui  o  v⟨ɛ̃⟩
src    [lad]  [gallo]  [pt]  [pcd]
es     tú  oír  el/la  viento
pt     tu  ouvir  o  vento
σ      4
```

## Género (sustantivos pueden mezclar fuentes; verbos no)

Par masculino/femenino elegido por sílabas, independiente.
Ejemplo permitido: M `gat` [ca] + F `chatte` [fr].
El tema léxico del verbo es uno. Cada tiempo elige su propia fila de personas.

| glosa | M Vulgultra | src | σ | F Vulgultra | src | σ |
|---|---|---|---:|---|---|---:|
| gato | **⟨ɟ⟩at** | `fur` | 1 | **xat** | `fr` | 1 |
| perro | **ka⟨ŋ⟩** | `lij` | 1 | **l⟨ɛ⟩x** | `wa` | 1 |

## Tabla por concepto

| glosa | es | pt | fr | it | ca | Vulgultra | src | σ | por qué | bin |
|---|---|---|---|---|---|---|---|---:|---|---|
| a | a | a | à | a | a | **a** | `lmo` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| afilado | afilado | afiado | aigu | affilato | esmolat | **xpi⟨t͡s⟩** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| agua | agua | água | eau | acqua | aigua | **o** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| ala | ala | asa | aile | ala | ala | **al** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| algunos | algunos | alguns | quelques | alcuni | alguns | **ka⟨ʀ⟩k** | `frp` | 1 | σ=1; desempate por segmentos del léxico global | — |
| allí | allí | ali | là | lì | allà | **la** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| amarillo | amarillo | amarelo | jaune | giallo | groc | **⟨d͡ʒ⟩ald** | `lmo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| ancho | ancho | largo | large | largo | ample | **lar⟨ɟ⟩** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| animal | animal | animal | animal | animale | animal | **b⟨ɛ⟩t** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| apretar | apretar | apertar | presser | spremere | prémer | **strens** | `lmo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| apuñalar | apuñalar | esfaquear | poignarder | pugnalare | apunyalar | **pung** | `ruq` | 1 | única legal a σ=1 | — |
| aquí | aquí | aqui | ici | qui | aquí | **ki** | `lij` | 1 | σ=1; desempate por segmentos del léxico global | — |
| arena | arena | areia | sable | sabbia | sorra | **sab** | `pcd` | 1 | única legal a σ=1 | — |
| atar | atar | atar | lier | legare | lligar | **leg** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| año | año | ano | année | anno | any | **any** | `ca` | 1 | σ=1; desempate por segmentos del léxico global | — |
| beber | beber | beber | boire | bere | beure | **bai⟨ʀ⟩** | `nrf` | 1 | σ=1; desempate por segmentos del léxico global | — |
| blanco | blanco | branco | blanc | bianco | blanc | **bl⟨ɑ̃⟩** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| boca | boca | boca | bouche | bocca | boca | **bux** | `nrf` | 1 | σ=1; desempate por segmentos del léxico global | — |
| bosque | bosque | floresta | forêt | foresta | bosc | **bu⟨ɛ⟩sk** | `frp` | 1 | σ=1; desempate por segmentos del léxico global | — |
| bueno | bueno | bom | bon | buono | bo | **bon** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| cabeza | cabeza | cabeça | tête | testa | cap | **ko** | `lmo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| caer | caer | cair | tomber | cadere | caure | **kad** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | — |
| caliente | caliente | quente | chaud | caldo | calent | **c⟨õ⟩** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| caminar | caminar | andar | marcher | camminare | caminar | **ii** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| camino | camino | estrada | route | strada | camí | **str⟨ɛ⟩** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cantar | cantar | cantar | chanter | cantare | cantar | **kont** | `ruq` | 1 | única legal a σ=1 | — |
| carne | carne | carne | viande | carne | carn | **vi⟨ɑ̃⟩d** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cavar | cavar | cavar | creuser | scavare | cavar | **sap** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cazar | cazar | caçar | chasser | cacciare | caçar | **⟨c⟩ace** | `fur` | 2 | σ=2; desempate por segmentos del léxico global | opaco |
| ceniza | ceniza | cinza | cendre | cenere | cendra | **s⟨ɑ̃⟩t** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cerca | cerca | perto | près | vicino | prop | **p⟨ɾ⟩⟨ɛ⟩p** | `oc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| chupar | chupar | chupar | sucer | succhiare | xuclar | **sug** | `rup` | 1 | única legal a σ=1 | — |
| cielo | cielo | céu | ciel | cielo | cel | **cil** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| cinco | cinco | cinco | cinq | cinque | cinc | **s⟨ẽ⟩k** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cola | cola | rabo | queue | coda | cua | **kua** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | — |
| comer | comer | comer | manger | mangiare | menjar | **m⟨ə⟩k** | `rup` | 1 | única legal a σ=1 | — |
| con | con | com | avec | con | amb | **kont** | `lmo` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| congelar | congelar | congelar | geler | gelare | gelar | **⟨ð⟩l⟨ɛ⟩r** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| contar | contar | contar | compter | contare | comptar | **kumta** | `ca` | 2 | σ=2; desempate por segmentos del léxico global | adivinable |
| corazón | corazón | coração | cœur | cuore | cor | **k⟨ɔ⟩⟨ɾ⟩** | `oc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| correcto | correcto | correto | correct | corretto | correcte | **iuxt** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cortar | cortar | cortar | couper | tagliare | tallar | **taly** | `ruq` | 1 | única legal a σ=1 | — |
| corteza | corteza | casca | écorce | corteccia | escorça | **skuas** | `wa` | 1 | única legal a σ=1 | — |
| corto | corto | curto | court | corto | curt | **kurt** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| coser | coser | costurar | coudre | cucire | cosir | **kos** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cuatro | cuatro | quatro | quatre | quattro | quatre | **kuat** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cuello | cuello | pescoço | cou | collo | coll | **k⟨ɔ⟩l** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cuerda | cuerda | corda | corde | corda | corda | **k⟨ɔ⟩⟨ʀ⟩d** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cuerno | cuerno | chifre | corne | corno | banya | **kuan** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cuándo | cuándo | quando | quand | quando | quan | **kon** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| cómo | cómo | como | comment | come | com | **kum** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| dar | dar | dar | donner | dare | donar | **da⟨ɾ⟩** | `gl` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| decir | decir | dizer | dire | dire | dir | **di** | `rgn` | 1 | σ=1; desempate por segmentos del léxico global | — |
| delgado | delgado | fino | mince | sottile | prim | **fin** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | — |
| derecha | derecha | direita | droite | destra | dreta | **d⟨ʀ⟩⟨ɛ⟩** | `frp` | 1 | σ=1; desempate por segmentos del léxico global | — |
| diente | diente | dente | dent | dente | dent | **dint** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| dormir | dormir | dormir | dormir | dormire | dormir | **dorm** | `ruq` | 1 | única legal a σ=1 | — |
| dos | dos | dois | deux | due | dos | **dos** | `lad` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| día | día | dia | jour | giorno | dia | **⟨d͡z⟩u⟨ə⟩** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | — |
| dónde | dónde | onde | où | dove | on | **dov** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| el | el | o | le | il | el | **lu** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| ellos | ellos | eles | ils | loro | ells | **lor** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| empujar | empujar | empurrar | pousser | spingere | empènyer | **sping** | `lmo` | 1 | única legal a σ=1 | — |
| en | en | em | dans | in | en | **an** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| entrañas | entrañas | tripas | entrailles | viscere | budells | **bu⟨ɛ⟩l** | `frp` | 1 | única legal a σ=1 | — |
| escupir | escupir | cuspir | cracher | sputare | escopir | **skuip** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | — |
| eso | eso | isso | cela | quello | aquell | **⟨t͡s⟩el** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| espalda | espalda | costas | dos | schiena | esquena | **d⟨ɔ⟩** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| esposa | esposa | esposa | épouse | moglie | muller | **moi** | `rgn` | 1 | σ=1; desempate por segmentos del léxico global | — |
| esposo | esposo | marido | mari | marito | marit | **om** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| esto | esto | isto | ceci | questo | aquest | **stu** | `ist` | 1 | σ=1; desempate por segmentos del léxico global | — |
| estrecho | estrecho | estreito | étroit | stretto | estret | **strat** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| estrella | estrella | estrela | étoile | stella | estrella | **st⟨æ⟩** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| flor | flor | flor | fleur | fiore | flor | **fiur** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| flotar | flotar | flutuar | flotter | galleggiare | flotar | **flota⟨ɾ⟩** | `an` | 2 | σ=2; desempate por segmentos del léxico global | transparente |
| fluir | fluir | fluir | couler | fluire | fluir | **flui⟨ɾ⟩** | `ast` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| frotar | frotar | esfregar | frotter | strofinare | fregar | **frek** | `rup` | 1 | única legal a σ=1 | — |
| fruta | fruta | fruta | fruit | frutto | fruita | **f⟨ɾ⟩⟨y⟩t** | `gsc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| frío | frío | frio | froid | freddo | fred | **f⟨ʀ⟩⟨ɛ⟩** | `frp` | 1 | σ=1; desempate por segmentos del léxico global | — |
| fuego | fuego | fogo | feu | fuoco | foc | **fi⟨ɔ⟩k** | `oc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| gata | gata | gata | chatte | gatta | gata | **xat** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| gato | gato | gato | chat | gatto | gat | **⟨ɟ⟩at** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| girar | girar | girar | tourner | girare | girar | **gia** | `lij` | 1 | única legal a σ=1 | — |
| golpear | golpear | bater | frapper | colpire | pegar | **bat** | `lmo` | 1 | única legal a σ=1 | — |
| grande | grande | grande | grand | grande | gran | **gr⟨ə̃⟩nd** | `rgn` | 1 | σ=1; desempate por segmentos del léxico global | — |
| grasa | grasa | gordura | graisse | grasso | greix | **gras** | `rgn` | 1 | σ=1; desempate por segmentos del léxico global | — |
| grueso | grueso | grosso | épais | spesso | gruixut | **gros** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| gusano | gusano | verme | ver | verme | cuc | **v⟨ɛ⟩** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| hielo | hielo | gelo | glace | ghiaccio | gel | **glac** | `rm` | 1 | σ=1; desempate por segmentos del léxico global | — |
| hierba | hierba | erva | herbe | erba | herba | **⟨ɛ⟩⟨ʀ⟩b** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| hinchar | hinchar | inchar | enfler | gonfiare | inflar | **gunfi⟨ɛ⟩r** | `eml` | 2 | σ=2; desempate por segmentos del léxico global | opaco |
| hoja | hoja | folha | feuille | foglia | fulla | **fue** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| hombre | hombre | homem | homme | uomo | home | **om** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| hueso | hueso | osso | os | osso | os | **⟨ɔ⟩s** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| huevo | huevo | ovo | œuf | uovo | ou | **⟨y⟩** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| humo | humo | fumo | fumée | fumo | fum | **dim** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| hígado | hígado | fígado | foie | fegato | fetge | **fu⟨ɛ⟩t** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| izquierda | izquierda | esquerda | gauche | sinistra | esquerra | **⟨h⟩⟨ɛ̃⟩c** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| jugar | jugar | jogar | jouer | giocare | jugar | **⟨d͡ʒ⟩iok** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | — |
| lago | lago | lago | lac | lago | llac | **lak** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| lanzar | lanzar | atirar | jeter | lanciare | llançar | **tra** | `lmo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| largo | largo | longo | long | lungo | llarg | **lu⟨ŋ⟩k** | `gsc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| lavar | lavar | lavar | laver | lavare | rentar | **spel** | `ruq` | 1 | única legal a σ=1 | — |
| lejos | lejos | longe | loin | lontano | lluny | **l⟨ɥ⟩⟨ɛ̃⟩** | `frp` | 1 | σ=1; desempate por segmentos del léxico global | — |
| lengua | lengua | língua | langue | lingua | llengua | **l⟨ɛ̃⟩u** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| liso | liso | liso | lisse | liscio | llis | **lis** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| lleno | lleno | cheio | plein | pieno | ple | **pl⟨ɛ̃⟩** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| lluvia | lluvia | chuva | pluie | pioggia | pluja | **ple** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| luna | luna | lua | lune | luna | lluna | **l⟨ɛ⟩n** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| madre | madre | mãe | mère | madre | mare | **m⟨ɐ̃⟩i** | `pt` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| malo | malo | mau | mauvais | cattivo | dolent | **gram** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| mano | mano | mão | main | mano | mà | **man** | `oc` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| mar | mar | mar | mer | mare | mar | **ma⟨ɾ⟩** | `gl` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| matar | matar | matar | tuer | uccidere | matar | **t⟨ɥ⟩a** | `frp` | 1 | σ=1; desempate por segmentos del léxico global | — |
| mojado | mojado | molhado | mouillé | bagnato | mullat | **ud** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| montaña | montaña | montanha | montagne | montagna | muntanya | **mont** | `fur` | 1 | σ=1; desempate por segmentos del léxico global | — |
| morder | morder | morder | mordre | mordere | mossegar | **m⟨ɔ⟩⟨ʀ⟩d** | `pcd` | 1 | única legal a σ=1 | — |
| morir | morir | morrer | mourir | morire | morir | **mui** | `lij` | 1 | σ=1; desempate por segmentos del léxico global | — |
| muchos | muchos | muitos | beaucoup | molti | molts | **mul⟨t͡sʲ⟩** | `ro` | 1 | σ=1; desempate por segmentos del léxico global | — |
| mujer | mujer | mulher | femme | donna | dona | **f⟨ɑ⟩m** | `nrf` | 1 | σ=1; desempate por segmentos del léxico global | — |
| nadar | nadar | nadar | nager | nuotare | nedar | **nue** | `pms` | 1 | única legal a σ=1 | — |
| nariz | nariz | nariz | nez | naso | nas | **n⟨ɛ⟩z** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| negro | negro | preto | noir | nero | negre | **ner** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| niebla | niebla | nevoeiro | brouillard | nebbia | boira | **b⟨ʀ⟩u⟨h⟩⟨ø⟩⟨ʀ⟩** | `wa` | 2 | σ=2; desempate por segmentos del léxico global | opaco |
| nieve | nieve | neve | neige | neve | neu | **n⟨æ⟩** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| niño | niño | criança | enfant | bambino | nen | **n⟨ɛ⟩n** | `ca` | 1 | σ=1; desempate por segmentos del léxico global | — |
| no | no | não | non | non | no | **nen** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| noche | noche | noite | nuit | notte | nit | **ni⟨ɛ⟩** | `nrf` | 1 | σ=1; desempate por segmentos del léxico global | — |
| nombre | nombre | nome | nom | nome | nom | **nun** | `gsc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| nosotros | nosotros | nós | nous | noi | nosaltres | **nus** | `rm` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| nube | nube | nuvem | nuage | nuvola | núvol | **niv** | `rm` | 1 | σ=1; desempate por segmentos del léxico global | — |
| nuevo | nuevo | novo | nouveau | nuovo | nou | **nov** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| ojo | ojo | olho | œil | occhio | ull | **⟨œ⟩i** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| oler | oler | cheirar | sentir | odorare | ensumar | **s⟨ɛ̃⟩ti** | `frp` | 2 | σ=2; desempate por segmentos del léxico global | opaco |
| oreja | oreja | orelha | oreille | orecchio | orella | **⟨ɔ⟩⟨ð⟩⟨ɛ⟩l** | `nrf` | 2 | σ=2; desempate por segmentos del léxico global | — |
| otro | otro | outro | autre | altro | altre | **⟨ɒ⟩t** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| oír | oír | ouvir | entendre | sentire | sentir | **ui⟨ʀ⟩** | `gallo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| padre | padre | pai | père | padre | pare | **p⟨ɛ⟩⟨ʀ⟩** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| palo | palo | pau | bâton | bastone | pal | **b⟨ə⟩⟨t͡s⟩** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| parar | parar | ficar | tenir | stare | estar | **sta** | `lij` | 1 | σ=1; desempate por segmentos del léxico global | — |
| partir | partir | fender | fendre | spaccare | fendre | **f⟨ɛ̃⟩t** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pecho | pecho | peito | sein | petto | pit | **s⟨ɨ⟩n** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pelear | pelear | lutar | combattre | combattere | lluitar | **bat** | `pcd` | 1 | única legal a σ=1 | — |
| pelo | pelo | cabelo | cheveu | capello | cabell | **per** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pensar | pensar | pensar | penser | pensare | pensar | **pensa** | `gsc` | 2 | σ=2; desempate por segmentos del léxico global | transparente |
| pequeño | pequeño | pequeno | petit | piccolo | petit | **cit** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | — |
| perra | perra | cadela | chienne | cagna | gossa | **l⟨ɛ⟩x** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| perro | perro | cão | chien | cane | gos | **ka⟨ŋ⟩** | `lij` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| persona | persona | pessoa | personne | persona | persona | **uom** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pesado | pesado | pesado | lourd | pesante | pesat | **grev** | `rm` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pez | pez | peixe | poisson | pesce | peix | **pax** | `dlm` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| pie | pie | pé | pied | piede | peu | **pi** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| piedra | piedra | pedra | pierre | pietra | pedra | **pi⟨ʀ⟩** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| piel | piel | pele | peau | pelle | pell | **pel** | `gl` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| pierna | pierna | perna | jambe | gamba | cama | **⟨ʒ⟩⟨ɑ̃⟩b** | `nrf` | 1 | σ=1; desempate por segmentos del léxico global | — |
| piojo | piojo | piolho | pou | pidocchio | poll | **poly** | `ca` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pluma | pluma | pena | plume | piuma | ploma | **pl⟨y⟩m** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pocos | pocos | poucos | peu | pochi | pocs | **p⟨ø⟩** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| podrido | podrido | podre | pourri | marcio | podrit | **muas** | `dlm` | 1 | σ=1; desempate por segmentos del léxico global | — |
| polvo | polvo | pó | poussière | polvere | pols | **prau** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| porque | porque | porque | car | perché | perquè | **ke** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| pájaro | pájaro | pássaro | oiseau | uccello | ocell | **puly** | `rup` | 1 | única legal a σ=1 | — |
| quemar | quemar | queimar | brûler | bruciare | cremar | **ard** | `rup` | 1 | única legal a σ=1 | — |
| quién | quién | quem | qui | chi | qui | **ki** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| qué | qué | que | quoi | che | què | **ke** | `an` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| rascar | rascar | coçar | gratter | grattare | gratar | **zgair** | `ruq` | 1 | única legal a σ=1 | — |
| raíz | raíz | raiz | racine | radice | arrel | **rai⟨θ⟩** | `an` | 1 | σ=1; desempate por segmentos del léxico global | — |
| recto | recto | direito | droit | dritto | recte | **dre⟨t͡ɕ⟩** | `rm` | 1 | σ=1; desempate por segmentos del léxico global | — |
| redondo | redondo | redondo | rond | rotondo | rodó | **⟨ʀ⟩⟨ɔ̃⟩** | `fr` | 1 | σ=1; desempate por segmentos del léxico global | — |
| respirar | respirar | respirar | respirer | respirare | respirar | **respia** | `lij` | 2 | σ=2; desempate por segmentos del léxico global | — |
| reír | reír | rir | rire | ridere | riure | **⟨ʁ⟩i⟨ɾ⟩** | `pt` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| rodilla | rodilla | joelho | genou | ginocchio | genoll | **⟨d͡ʒ⟩enun⟨kʲ⟩** | `ro` | 2 | σ=2; desempate por segmentos del léxico global | opaco |
| rojo | rojo | vermelho | rouge | rosso | roig | **r⟨ʌ⟩s** | `eml` | 1 | σ=1; desempate por segmentos del léxico global | — |
| romo | romo | cego | émoussé | smussato | rom | **rom** | `ca` | 1 | σ=1; desempate por segmentos del léxico global | — |
| río | río | rio | rivière | fiume | riu | **fi⟨ũ⟩** | `rgn` | 1 | σ=1; desempate por segmentos del léxico global | — |
| saber | saber | saber | savoir | sapere | saber | **xti** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| sal | sal | sal | sel | sale | sal | **se** | `nrf` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| sangre | sangre | sangue | sang | sangue | sang | **sang** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | — |
| secar | secar | enxugar | essuyer | asciugare | eixugar | **sterg** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| seco | seco | seco | sec | secco | sec | **sek** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| semilla | semilla | semente | graine | seme | llavor | **grun** | `dlm` | 1 | σ=1; desempate por segmentos del léxico global | — |
| sentar | sentar | sentar | asseoir | sedere | seure | **xed** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | — |
| ser | ser | ser | être | essere | ser | **se⟨ɾ⟩** | `an` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| serpiente | serpiente | serpente | serpent | serpente | serp | **s⟨ø⟩rp** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| si | si | se | si | se | si | **si** | `es` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| sol | sol | sol | soleil | sole | sol | **sol** | `lad` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| sonreír | sonreír | sorrir | sourire | sorridere | somriure | **suri** | `lld` | 2 | σ=2; desempate por segmentos del léxico global | adivinable |
| soplar | soplar | soprar | souffler | soffiare | bufar | **sfia** | `lmo` | 1 | única legal a σ=1 | — |
| sucio | sucio | sujo | sale | sporco | brut | **spork** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | — |
| temer | temer | temer | craindre | temere | témer | **k⟨ʀ⟩⟨ɛ̃⟩d** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| tener | tener | ter | tenir | tenere | tenir | **te⟨ɾ⟩** | `gl` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| tierra | tierra | terra | terre | terra | terra | **mund** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | — |
| tirar | tirar | puxar | tirer | tirare | estirar | **tia** | `lij` | 1 | σ=1; desempate por segmentos del léxico global | — |
| todo | todo | todo | tout | tutto | tot | **tot** | `an` | 1 | σ=1; desempate por segmentos del léxico global | — |
| tres | tres | três | trois | tre | tres | **trei** | `ruo` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| tú | tú | tu | tu | tu | tu | **tu** | `lad` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| uno | uno | um | un | uno | un | **⟨œ̃⟩** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| uña | uña | unha | ongle | unghia | ungla | **⟨ɔ̃⟩k** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| venir | venir | vir | venir | venire | venir | **vni** | `pms` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| ver | ver | ver | voir | vedere | veure | **ved** | `rup` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| verde | verde | verde | vert | verde | verd | **v⟨ɛ⟩rt** | `ca` | 1 | σ=1; desempate por segmentos del léxico global | — |
| viejo | viejo | velho | vieux | vecchio | vell | **vi⟨ɛ⟩ly** | `gsc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| viento | viento | vento | vent | vento | vent | **v⟨ɛ̃⟩** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| vientre | vientre | ventre | ventre | pancia | ventre | **v⟨ɛ̃⟩t** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | — |
| vivir | vivir | viver | vivre | vivere | viure | **viv** | `pcd` | 1 | σ=1; desempate por segmentos del léxico global | — |
| volar | volar | voar | voler | volare | volar | **vua⟨ɾ⟩** | `pt` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| vomitar | vomitar | vomitar | vomir | vomitare | vomitar | **vom** | `ruq` | 1 | única legal a σ=1 | — |
| vosotros | vosotros | vocês | vous | voi | vosaltres | **b⟨ɔ⟩is** | `sc` | 1 | σ=1; desempate por segmentos del léxico global | — |
| y | y | e | et | e | i | **⟨ɛ⟩** | `wa` | 1 | σ=1; desempate por segmentos del léxico global | transparente |
| yacer | yacer | jazer | gésir | giacere | jeure | **kulk** | `ruq` | 1 | σ=1; desempate por segmentos del léxico global | — |
| yo | yo | eu | je | io | jo | **i** | `ist` | 1 | σ=1; desempate por segmentos del léxico global | adivinable |
| árbol | árbol | árvore | arbre | albero | arbre | **l⟨ɐ⟩n** | `lld` | 1 | σ=1; desempate por segmentos del léxico global | — |
| él | él | ele | il | lui | ell | **el** | `gl` | 1 | σ=1; desempate por segmentos del léxico global | transparente |

## Apéndice: SA ≠ greedy-phones

| glosa | SA | src | σ | greedy-phones | src | σ | razón |
|---|---|---|---:|---|---|---:|---|
| a | a | `lmo` | 1 | a | `an` | 1 | misma σ, otra forma |
| ala | al | `gallo` | 1 | ial | `dlm` | 1 | misma σ, otra forma |
| allí | la | `gallo` | 1 | ci | `co` | 1 | misma σ, otra forma |
| amarillo | ⟨d͡ʒ⟩ald | `lmo` | 1 | g⟨ɾ⟩⟨ɔ⟩k | `ca` | 1 | misma σ, otra forma |
| animal | b⟨ɛ⟩t | `pcd` | 1 | b⟨ɛ⟩t | `nrf` | 1 | misma σ, otra forma |
| apretar | strens | `lmo` | 1 | strenc | `fur` | 1 | misma σ, otra forma |
| aquí | ki | `lij` | 1 | kauk | `dlm` | 1 | misma σ, otra forma |
| atar | leg | `ruq` | 1 | lie | `fr` | 1 | misma σ, otra forma |
| beber | bai⟨ʀ⟩ | `nrf` | 1 | bar | `dlm` | 1 | misma σ, otra forma |
| blanco | bl⟨ɑ̃⟩ | `gallo` | 1 | bla⟨ŋ⟩ | `ca` | 1 | misma σ, otra forma |
| boca | bux | `nrf` | 1 | bux | `fr` | 1 | misma σ, otra forma |
| bosque | bu⟨ɛ⟩sk | `frp` | 1 | b⟨ɔ⟩sk | `ca` | 1 | misma σ, otra forma |
| bueno | bon | `fur` | 1 | b⟨ɔ⟩ | `ca` | 1 | misma σ, otra forma |
| cabeza | ko | `lmo` | 1 | kap | `ca` | 1 | misma σ, otra forma |
| caer | kad | `rup` | 1 | x⟨ɛ⟩⟨ʀ⟩ | `gallo` | 1 | misma σ, otra forma |
| caliente | c⟨õ⟩ | `wa` | 1 | kuald | `dlm` | 1 | misma σ, otra forma |
| carne | vi⟨ɑ̃⟩d | `fr` | 1 | karn | `ca` | 1 | misma σ, otra forma |
| cavar | sap | `ruq` | 1 | fui | `gallo` | 1 | misma σ, otra forma |
| cazar | ⟨c⟩ace | `fur` | 2 | ka⟨θ⟩a⟨ɾ⟩ | `an` | 2 | misma σ, otra forma |
| cerca | p⟨ɾ⟩⟨ɛ⟩p | `oc` | 1 | p⟨ɾ⟩⟨ɔ⟩p | `ca` | 1 | misma σ, otra forma |
| cielo | cil | `fur` | 1 | s⟨ɛ⟩l | `ca` | 1 | misma σ, otra forma |
| cola | kua | `pms` | 1 | ko | `eml` | 1 | misma σ, otra forma |
| con | kont | `lmo` | 1 | kon | `an` | 1 | misma σ, otra forma |
| contar | kumta | `ca` | 2 | konta⟨ɾ⟩ | `an` | 2 | misma σ, otra forma |
| corazón | k⟨ɔ⟩⟨ɾ⟩ | `oc` | 1 | k⟨ɔ⟩r | `ca` | 1 | misma σ, otra forma |
| correcto | iuxt | `lld` | 1 | drat | `dlm` | 1 | misma σ, otra forma |
| corto | kurt | `eml` | 1 | kurt | `ca` | 1 | misma σ, otra forma |
| coser | kos | `rup` | 1 | c⟨ø⟩d | `pcd` | 1 | misma σ, otra forma |
| cuatro | kuat | `wa` | 1 | kat | `nrf` | 1 | misma σ, otra forma |
| cuello | k⟨ɔ⟩l | `pms` | 1 | k⟨ɔ⟩ly | `ca` | 1 | misma σ, otra forma |
| cuerda | k⟨ɔ⟩⟨ʀ⟩d | `pcd` | 1 | k⟨ɔ⟩⟨ʀ⟩d | `fr` | 1 | misma σ, otra forma |
| cuerno | kuan | `wa` | 1 | k⟨ɔ⟩⟨ʀ⟩n | `fr` | 1 | misma σ, otra forma |
| cuándo | kon | `ruq` | 1 | kuan | `an` | 1 | misma σ, otra forma |
| cómo | kum | `ruq` | 1 | k⟨ɔ⟩m | `ca` | 1 | misma σ, otra forma |
| dar | da⟨ɾ⟩ | `gl` | 1 | da⟨ɾ⟩ | `an` | 1 | misma σ, otra forma |
| decir | di | `rgn` | 1 | di | `ca` | 1 | misma σ, otra forma |
| delgado | fin | `pms` | 1 | p⟨ɾ⟩im | `ca` | 1 | misma σ, otra forma |
| derecha | d⟨ʀ⟩⟨ɛ⟩ | `frp` | 1 | d⟨ʀ⟩uat | `fr` | 1 | misma σ, otra forma |
| diente | dint | `fur` | 1 | den | `ca` | 1 | misma σ, otra forma |
| dos | dos | `lad` | 1 | dos | `an` | 1 | misma σ, otra forma |
| dónde | dov | `eml` | 1 | an | `an` | 1 | misma σ, otra forma |
| el | lu | `rup` | 1 | o | `an` | 1 | misma σ, otra forma |
| ellos | lor | `fur` | 1 | els | `an` | 1 | misma σ, otra forma |
| en | an | `ruq` | 1 | en | `an` | 1 | misma σ, otra forma |
| escupir | skuip | `rup` | 1 | spoit | `dlm` | 1 | misma σ, otra forma |
| eso | ⟨t͡s⟩el | `ruq` | 1 | kol | `dlm` | 1 | misma σ, otra forma |
| espalda | d⟨ɔ⟩ | `wa` | 1 | duas | `dlm` | 1 | misma σ, otra forma |
| esposa | moi | `rgn` | 1 | muir | `fur` | 1 | misma σ, otra forma |
| esposo | om | `lld` | 1 | mar | `fur` | 1 | misma σ, otra forma |
| esto | stu | `ist` | 1 | kost | `dlm` | 1 | misma σ, otra forma |
| estrecho | strat | `eml` | 1 | xtre⟨t͡ɕ⟩ | `rm` | 1 | misma σ, otra forma |
| flor | fiur | `pms` | 1 | flo⟨ɾ⟩ | `an` | 1 | misma σ, otra forma |
| fluir | flui⟨ɾ⟩ | `ast` | 1 | flui⟨ɾ⟩ | `an` | 1 | misma σ, otra forma |
| fruta | f⟨ɾ⟩⟨y⟩t | `gsc` | 1 | froit | `dlm` | 1 | misma σ, otra forma |
| frío | f⟨ʀ⟩⟨ɛ⟩ | `frp` | 1 | f⟨ɾ⟩⟨ɛ⟩t | `ca` | 1 | misma σ, otra forma |
| fuego | fi⟨ɔ⟩k | `oc` | 1 | fueu | `ast` | 1 | misma σ, otra forma |
| gato | ⟨ɟ⟩at | `fur` | 1 | gat | `ca` | 1 | misma σ, otra forma |
| grasa | gras | `rgn` | 1 | g⟨ɾ⟩ex | `ca` | 1 | misma σ, otra forma |
| grueso | gros | `fur` | 1 | dais | `dlm` | 1 | misma σ, otra forma |
| gusano | v⟨ɛ⟩ | `gallo` | 1 | kuk | `ca` | 1 | misma σ, otra forma |
| hielo | glac | `rm` | 1 | ⟨ʒ⟩⟨ɛ⟩l | `ca` | 1 | misma σ, otra forma |
| hierba | ⟨ɛ⟩⟨ʀ⟩b | `pcd` | 1 | ⟨ɛ⟩⟨ʀ⟩b | `fr` | 1 | misma σ, otra forma |
| hinchar | gunfi⟨ɛ⟩r | `eml` | 2 | inca⟨ɾ⟩ | `an` | 2 | misma σ, otra forma |
| hoja | fue | `fur` | 1 | f⟨œ⟩i | `fr` | 1 | misma σ, otra forma |
| hombre | om | `lld` | 1 | ⟨ɔ⟩m | `fr` | 1 | misma σ, otra forma |
| hueso | ⟨ɔ⟩s | `fr` | 1 | ⟨ɔ⟩s | `ca` | 1 | misma σ, otra forma |
| huevo | ⟨y⟩ | `pcd` | 1 | ⟨ɔ⟩u | `ca` | 1 | misma σ, otra forma |
| humo | dim | `ruo` | 1 | f⟨œ̃⟩ | `frp` | 1 | misma σ, otra forma |
| hígado | fu⟨ɛ⟩t | `wa` | 1 | fua | `fr` | 1 | misma σ, otra forma |
| jugar | ⟨d͡ʒ⟩iok | `rup` | 1 | ⟨ʒ⟩⟨ɥ⟩e | `pcd` | 1 | misma σ, otra forma |
| lago | lak | `ruq` | 1 | liak | `ca` | 1 | misma σ, otra forma |
| lanzar | tra | `lmo` | 1 | truar | `dlm` | 1 | misma σ, otra forma |
| largo | lu⟨ŋ⟩k | `gsc` | 1 | liark | `ca` | 1 | misma σ, otra forma |
| lavar | spel | `ruq` | 1 | spel | `rup` | 1 | misma σ, otra forma |
| lejos | l⟨ɥ⟩⟨ɛ̃⟩ | `frp` | 1 | liuny | `ca` | 1 | misma σ, otra forma |
| lengua | l⟨ɛ̃⟩u | `wa` | 1 | l⟨ɑ̃⟩g | `fr` | 1 | misma σ, otra forma |
| liso | lis | `fur` | 1 | liis | `ca` | 1 | misma σ, otra forma |
| lleno | pl⟨ɛ̃⟩ | `pcd` | 1 | plen | `an` | 1 | misma σ, otra forma |
| lluvia | ple | `gallo` | 1 | pl⟨ɥ⟩i | `fr` | 1 | misma σ, otra forma |
| luna | l⟨ɛ⟩n | `gallo` | 1 | l⟨y⟩n | `fr` | 1 | misma σ, otra forma |
| malo | gram | `pms` | 1 | ri | `dlm` | 1 | misma σ, otra forma |
| mano | man | `oc` | 1 | man | `an` | 1 | misma σ, otra forma |
| mar | ma⟨ɾ⟩ | `gl` | 1 | ma⟨ɾ⟩ | `an` | 1 | misma σ, otra forma |
| matar | t⟨ɥ⟩a | `frp` | 1 | t⟨ɥ⟩e | `fr` | 1 | misma σ, otra forma |
| mojado | ud | `ruo` | 1 | ioit | `dlm` | 1 | misma σ, otra forma |
| montaña | mont | `fur` | 1 | muant | `dlm` | 1 | misma σ, otra forma |
| muchos | mul⟨t͡sʲ⟩ | `ro` | 1 | tan⟨c⟩ | `fur` | 1 | misma σ, otra forma |
| nariz | n⟨ɛ⟩z | `eml` | 1 | nas | `ca` | 1 | misma σ, otra forma |
| negro | ner | `lld` | 1 | fox | `dlm` | 1 | misma σ, otra forma |
| niebla | b⟨ʀ⟩u⟨h⟩⟨ø⟩⟨ʀ⟩ | `wa` | 2 | boi⟨ɾ⟩a | `an` | 2 | misma σ, otra forma |
| nieve | n⟨æ⟩ | `ruo` | 1 | nieu | `an` | 1 | misma σ, otra forma |
| no | nen | `pms` | 1 | no | `an` | 1 | misma σ, otra forma |
| noche | ni⟨ɛ⟩ | `nrf` | 1 | nueit | `an` | 1 | misma σ, otra forma |
| nombre | nun | `gsc` | 1 | n⟨ɔ⟩m | `ca` | 1 | misma σ, otra forma |
| nosotros | nus | `rm` | 1 | noi | `co` | 1 | misma σ, otra forma |
| nube | niv | `rm` | 1 | n⟨ɥ⟩a⟨ʒ⟩ | `fr` | 1 | misma σ, otra forma |
| nuevo | nov | `eml` | 1 | n⟨ɔ⟩u | `ca` | 1 | misma σ, otra forma |
| ojo | ⟨œ⟩i | `fr` | 1 | o⟨kʲ⟩ | `ro` | 1 | misma σ, otra forma |
| oler | s⟨ɛ̃⟩ti | `frp` | 2 | ole⟨ɾ⟩ | `an` | 2 | misma σ, otra forma |
| oreja | ⟨ɔ⟩⟨ð⟩⟨ɛ⟩l | `nrf` | 2 | o⟨ʀ⟩⟨ɛ⟩i | `fr` | 2 | misma σ, otra forma |
| oír | ui⟨ʀ⟩ | `gallo` | 1 | ⟨õ⟩⟨ʀ⟩ | `wa` | 1 | misma σ, otra forma |
| padre | p⟨ɛ⟩⟨ʀ⟩ | `wa` | 1 | pai | `an` | 1 | misma σ, otra forma |
| palo | b⟨ə⟩⟨t͡s⟩ | `rup` | 1 | pal | `ca` | 1 | misma σ, otra forma |
| parar | sta | `lij` | 1 | ta⟨ɾ⟩ | `ast` | 1 | misma σ, otra forma |
| partir | f⟨ɛ̃⟩t | `wa` | 1 | f⟨ɛ̃⟩d | `pcd` | 1 | misma σ, otra forma |
| pecho | s⟨ɨ⟩n | `rup` | 1 | pit | `ca` | 1 | misma σ, otra forma |
| pelo | per | `ruq` | 1 | pail | `dlm` | 1 | misma σ, otra forma |
| pensar | pensa | `gsc` | 2 | pensa⟨ɾ⟩ | `an` | 2 | misma σ, otra forma |
| pequeño | cit | `pms` | 1 | cen | `eml` | 1 | misma σ, otra forma |
| perra | l⟨ɛ⟩x | `wa` | 1 | xi⟨ɛ⟩n | `fr` | 1 | misma σ, otra forma |
| perro | ka⟨ŋ⟩ | `lij` | 1 | kan | `an` | 1 | misma σ, otra forma |
| persona | uom | `ruq` | 1 | ⟨d͡ʒ⟩in | `pcd` | 1 | misma σ, otra forma |
| pesado | grev | `rm` | 1 | paiz | `eml` | 1 | misma σ, otra forma |
| pez | pax | `dlm` | 1 | pex | `an` | 1 | misma σ, otra forma |
| pie | pi | `wa` | 1 | pie | `an` | 1 | misma σ, otra forma |
| piedra | pi⟨ʀ⟩ | `wa` | 1 | sas | `eml` | 1 | misma σ, otra forma |
| piel | pel | `gl` | 1 | piel | `an` | 1 | misma σ, otra forma |
| pierna | ⟨ʒ⟩⟨ɑ̃⟩b | `nrf` | 1 | guonb | `dlm` | 1 | misma σ, otra forma |
| pocos | p⟨ø⟩ | `fr` | 1 | pok | `eml` | 1 | misma σ, otra forma |
| polvo | prau | `ruq` | 1 | pols | `ca` | 1 | misma σ, otra forma |
| porque | ke | `ruo` | 1 | ka⟨ʀ⟩ | `fr` | 1 | misma σ, otra forma |
| pájaro | puly | `rup` | 1 | puly | `ruo` | 1 | misma σ, otra forma |
| quién | ki | `lld` | 1 | kien | `an` | 1 | misma σ, otra forma |
| recto | dre⟨t͡ɕ⟩ | `rm` | 1 | drat | `dlm` | 1 | misma σ, otra forma |
| redondo | ⟨ʀ⟩⟨ɔ̃⟩ | `fr` | 1 | t⟨ʌ⟩nd | `eml` | 1 | misma σ, otra forma |
| respirar | respia | `lij` | 2 | fiutar | `dlm` | 2 | misma σ, otra forma |
| reír | ⟨ʁ⟩i⟨ɾ⟩ | `pt` | 1 | rei⟨ɾ⟩ | `an` | 1 | misma σ, otra forma |
| rodilla | ⟨d͡ʒ⟩enun⟨kʲ⟩ | `ro` | 2 | ⟨ʒ⟩⟨ə⟩noly | `ca` | 2 | misma σ, otra forma |
| saber | xti | `ruo` | 1 | xti | `ro` | 1 | misma σ, otra forma |
| sal | se | `nrf` | 1 | sal | `an` | 1 | misma σ, otra forma |
| sangre | sang | `pms` | 1 | sa⟨ŋ⟩ | `ca` | 1 | misma σ, otra forma |
| secar | sterg | `ruq` | 1 | xterg | `rup` | 1 | misma σ, otra forma |
| seco | sek | `lld` | 1 | s⟨ɛ⟩k | `ca` | 1 | misma σ, otra forma |
| serpiente | s⟨ø⟩rp | `lld` | 1 | serp | `ca` | 1 | misma σ, otra forma |
| si | si | `es` | 1 | si | `an` | 1 | misma σ, otra forma |
| sol | sol | `lad` | 1 | sol | `an` | 1 | misma σ, otra forma |
| sonreír | suri | `lld` | 2 | su⟨ʁ⟩i⟨ɾ⟩ | `pt` | 2 | misma σ, otra forma |
| sucio | spork | `ruo` | 1 | b⟨ɾ⟩ut | `ca` | 1 | misma σ, otra forma |
| tener | te⟨ɾ⟩ | `gl` | 1 | t⟨ɨ⟩⟨ɾ⟩ | `pt` | 1 | misma σ, otra forma |
| tierra | mund | `pms` | 1 | t⟨ɛ⟩⟨ʀ⟩ | `fr` | 1 | misma σ, otra forma |
| tres | trei | `ruo` | 1 | t⟨ɾ⟩es | `an` | 1 | misma σ, otra forma |
| tú | tu | `lad` | 1 | tu | `an` | 1 | misma σ, otra forma |
| uno | ⟨œ̃⟩ | `pcd` | 1 | un | `an` | 1 | misma σ, otra forma |
| uña | ⟨ɔ̃⟩k | `wa` | 1 | ⟨ɔ̃⟩g | `pcd` | 1 | misma σ, otra forma |
| venir | vni | `pms` | 1 | vniir | `eml` | 1 | misma σ, otra forma |
| ver | ved | `rup` | 1 | ve⟨ɾ⟩ | `ast` | 1 | misma σ, otra forma |
| viejo | vi⟨ɛ⟩ly | `gsc` | 1 | vely | `ca` | 1 | misma σ, otra forma |
| viento | v⟨ɛ̃⟩ | `pcd` | 1 | ven | `ca` | 1 | misma σ, otra forma |
| vientre | v⟨ɛ̃⟩t | `wa` | 1 | b⟨œ⟩i | `gallo` | 1 | misma σ, otra forma |
| vivir | viv | `pcd` | 1 | vi | `lld` | 1 | misma σ, otra forma |
| volar | vua⟨ɾ⟩ | `pt` | 1 | ⟨ʒ⟩ua | `lij` | 1 | misma σ, otra forma |
| vosotros | b⟨ɔ⟩is | `sc` | 1 | voi | `co` | 1 | misma σ, otra forma |
| y | ⟨ɛ⟩ | `wa` | 1 | i | `an` | 1 | misma σ, otra forma |
| yacer | kulk | `ruq` | 1 | zak | `rup` | 1 | misma σ, otra forma |
| yo | i | `ist` | 1 | io | `an` | 1 | misma σ, otra forma |
| él | el | `gl` | 1 | el | `an` | 1 | misma σ, otra forma |

## Caveats

- La glosa del scorecard es española; el `id` inglés del gold list no es fuente.
- El inglés no es lengua fuente. El latín está reservado y no entra en el knapsack.
- Epitran usa la lect hermana cuando no hay mapa propio (Oil←fr, retorromance y dálmata←it, asturiano←es, oriental←ro): `água`→`aga`, `olho`→`olo`, `ojo`/`rojo`→`okso`/`rokso`. `chat`→`xa` es la ortografía de `ʃ`.
- Las desinencias comparan tablas de lect atestiguadas y una tabla productiva hecha con segmentos observados; esta última no afirma que sus combinaciones sean morfemas atestiguados. El recocido solo mueve raíces dentro del corte de σ mínima.
