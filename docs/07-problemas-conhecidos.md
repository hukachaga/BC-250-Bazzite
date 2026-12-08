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

## Clock da GPU estranho no MangoHud

Com o `cyan-skillfish-governor-smu` ativo, o MangoHud e o `pp_dpm_sclk` podem mostrar valores
errados. É visual: o governor ajusta o clock por fora do driver.

## `unknown parameter 'bc250_cc_write_mode' ignored`

O karg só existe no kernel `linux-cachyos-bc250`. No Bazzite é ignorado e inofensivo.

## Avisos do amdgpu no boot

`dal_irq_service_ack` / `dal_irq_service_set` (WARN) e "Failed to clear hpd(rx)" aparecem em todos
os boots, nos kernels 7.2 e 7.3. Não impedem o uso.
