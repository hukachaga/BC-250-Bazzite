# 7. Problemas conhecidos

## Tela preta depois do boot (sistema funcionando)

**Sintoma:** o sistema sobe (SSH responde, a Steam roda), mas a tela fica preta.

**O que acontece:** o gamescope acha o monitor, liga a imagem e, segundos depois, o monitor
**some do DisplayPort** (`drm: current connector 'DP-1' disconnected` no journal) e não volta. Na
placa testada isso aconteceu com um monitor Samsung que desliga o DisplayPort ao entrar em economia
de energia durante o boot. Com um projetor no mesmo cabo, não aconteceu.

**Resolve:** desligar e ligar o monitor, ou **tirar e recolocar o cabo**. A imagem volta na hora.

Conferir pelo SSH:

```bash
for c in /sys/class/drm/card*-*/status; do echo "$c $(cat $c)"; done
journalctl -b -t gamescope-session-plus | grep -E "drm: (Connector|selecting|current|cannot)"
```

Se acontecer sempre com o seu monitor: desative no menu do monitor a opção de economia de energia /
"detecção automática de entrada". Adaptadores DisplayPort → HDMI baratos também causam isso.

A BC-250 só tem saída **DisplayPort**. Para TV ou projetor HDMI, use um adaptador **ativo**.

## "Previous system reset reason … parity error"

Aparece no `dmesg` em **todos** os boots desta placa, inclusive depois de desligar normalmente. Não
indica travamento. Não use essa linha para diagnosticar instabilidade de tensão.

## O driver diz 24 CUs

`active_cu_number 24` é esperado no Bazzite: as 40 CUs são liberadas depois do boot pelo UMR. Confira
pelo serviço (`journalctl -b -u bc250-cu-live-manager`), não pelo driver. Veja o capítulo 3.

## As 40 CUs falham em alguns boots

`UMR_INSTANCE` fixo em `/etc/bc250-cu-live-manager.conf`. Apague a linha (capítulo 3).

## A máquina inteira congela em jogo pesado

Sintoma: no meio de um jogo pesado (ex.: um jogo de PS5 no Kyty) a imagem para, nada responde e é preciso
desligar no botão. O `journalctl -b -1` termina de repente, sem nenhum erro — o chip trava antes de
registrar qualquer coisa. Os suspeitos são os ajustes que levam a BC-250 ao limite: o teto da GPU
(1850 MHz na curva REV2) e o undervolt da CPU (`scale = -38`).

Para descobrir qual é, use [`scripts/bc250-teste-estabilidade.sh`](../scripts/bc250-teste-estabilidade.sh)
e teste um de cada vez, jogando 15–20 min em cada passo com o [painel](../monitor/README.md) aberto no
celular (se congelar, a última leitura fica na tela):

1. `aplicar` → GPU em 1500 MHz e OC da CPU desligado; **desligue** e ligue a BC-250. Se ainda congelar,
   o problema não são os ajustes.
2. `restaurar` religa só o OC da CPU; depois `gpu 1500` para manter a GPU baixa. Congelou → é o
   undervolt da CPU (tente `scale` mais suave, como -30 ou -25, em `/etc/bc250-smu-oc.conf`).
3. `gpu 1700`, depois `gpu 1850`. O primeiro valor que congela é o seu limite; fique um degrau abaixo.
4. `restaurar` quando terminar (volta a config guardada e reaplica o OC).

Diferencie dos **fechamentos do emulador**: se o jogo fecha sozinho e você volta para a Steam (log do
Kyty com `exit=70`), a máquina não travou — é bug do Kyty (capítulo 4).

Resultado na BC-250 deste guia (um jogo pesado de PS5, sessões de 27–50 min): 1500 MHz sem OC, 1500 com
OC, 1700 com OC e 1850 com OC rodaram sem congelar; a mesma config de 1850 já tinha congelado duas
vezes nos primeiros minutos de jogo, sem repetir depois. Ficou em 1850; se for usar a máquina em
apresentação, 1700 MHz dá margem por uns 8% de clock a menos no pico.

O journal do Bazzite gira rápido com os avisos da Steam e do kernel: logs de boots de poucas horas atrás
podem sumir. Se congelar, investigue logo depois de religar.

## Clock da GPU estranho no MangoHud

Com o `cyan-skillfish-governor-smu` ativo, o MangoHud e o `pp_dpm_sclk` podem mostrar valores
errados. É visual: o governor ajusta o clock por fora do driver.

## `unknown parameter 'bc250_cc_write_mode' ignored`

O karg só existe no kernel `linux-cachyos-bc250`. No Bazzite é ignorado e inofensivo.

## Avisos do amdgpu no boot

`dal_irq_service_ack` / `dal_irq_service_set` (WARN) e "Failed to clear hpd(rx)" aparecem em todos
os boots, nos kernels 7.2 e 7.3. Não impedem o uso.
