# 3. GPU: 40 CUs e curva REV2

## Como as 40 CUs funcionam no Bazzite

A GPU da BC-250 tem 40 CUs físicas, mas o driver enumera **24**. No Bazzite elas são liberadas
**depois do boot** pelo `bc250-cu-live-manager` (base:
[WinnieLV/bc250-cu-live-manager](https://github.com/WinnieLV/bc250-cu-live-manager)), que usa o
**UMR** para escrever nos registradores de roteamento de WGP (`CC_GC_SHADER_ARRAY_CONFIG`,
`SPI_PG_ENABLE_STATIC_WGP_MASK`, `RLC_PG_ALWAYS_ON_WGP_MASK`).

- O perfil fica em `/etc/bc250-cu-live-manager.conf`: `BC250_WGP_MASKS=0x1f,0x1f,0x1f,0x1f` = 5 WGPs
  × 4 arrays × 2 CUs = **40 CUs**.
- O driver **continua dizendo 24** (`active_cu_number 24` no `dmesg`, e o KytyPS5 avisa isso). É
  esperado com esse método. Para o driver ver 40 desde o boot é preciso o kernel
  [linux-cachyos-bc250](https://github.com/MastaG/linux-cachyos-bc250) com
  `amdgpu.bc250_cc_write_mode=3` (só no CachyOS).
- Ganho: grande em computação, pequeno em jogos (a doc da comunidade cita +4,4% no glmark2).

Conferir no boot:

```bash
journalctl -b -u bc250-cu-live-manager -o cat
# [ OK ] dispatch registers updated (40/40 CUs target)
```

## A falha no boot (e a correção)

**Sintoma:** as 40 CUs funcionam "às vezes". No journal aparece
`failed to read …mmSPI_PG_ENABLE_STATIC_WGP_MASK with umr`.

**Causa:** o arquivo de configuração tinha `UMR_INSTANCE=1` fixo. A GPU às vezes é o dispositivo DRI
**0**, às vezes o **1**: depende de o `simpledrm` (vídeo do firmware) carregar antes do `amdgpu`. Com
o número fixo, o UMR procura a GPU no lugar errado em boa parte dos boots. Na placa testada, o serviço
falhou em 5 de 6 boots.

**Correção:** apagar a linha. Sem ela, o script acha a GPU pelo endereço PCI (`1002:13fe`) a cada boot.

```bash
sudo sed -i '/^UMR_INSTANCE=/d' /etc/bc250-cu-live-manager.conf
```

(Essa é a etapa 2 do `scripts/bc250-bazzite-setup.sh`.)

> ⚠️ **"Salvar tabela de boot"** no BC250 Quick Access, no Control Center ou via
> `ujust bc250-cu-save-boot` **grava a linha de novo** com o número do boot atual. Se usar, apague a
> linha outra vez. O `scripts/bc250-check.sh` avisa quando ela voltou.

## Curva REV2 do governor

O `cyan-skillfish-governor-smu` sobe e desce o clock da GPU conforme a carga e aplica a tensão de
cada ponto da curva direto no SMU. Config: `/etc/cyan-skillfish-governor-smu/config.toml`.

Este guia usa a curva **REV2** do guia KytyPS5 para BC-250 ("BC250_KytyPS5_Bazzite_REV2"), com mais
folga de tensão do que as curvas de undervolt agressivas, porque com 40 CUs a GPU pede mais:

| MHz | 400 | 1000 | 1300 | 1500 | 1600 | 1700 | 1800 | 1850 |
|---|---|---|---|---|---|---|---|---|
| mV | 700 | 720 | 790 | 820 | 840 | 860 | 875 | 885 |

- Faixa 400–1850 MHz; throttle em **75 °C**, volta aos 70 °C; carga-alvo 0,50–0,65.
- Arquivo pronto: [configs/cyan-skillfish-governor-smu/config.rev2.toml](../configs/cyan-skillfish-governor-smu/config.rev2.toml)
  (etapa 3 do script, que volta o backup sozinho se o governor não subir).
- Conferir: `journalctl -u cyan-skillfish-governor-smu -o cat | grep -E "verified|range"` →
  `SMU communication verified` e `allowed frequency range 400..=1850`.
- Se travar em jogo pesado: suba 10–15 mV nos pontos de cima (1600–1850).

> ⚠️ Depois de aplicar, **não aplique perfis de GPU** no BC250 Quick Access / Control Center: eles
> reescrevem esse arquivo.

### Sobre `set-method = "smu"` e `fix-metrics = true`

Há quem recomende `set-method = "kernel"` e `fix-metrics = false`, porque o modo `smu` escreve no
mailbox do SMU direto do espaço de usuário e pode colidir com pedidos do kernel (timeouts, reset da
GPU). No kernel do Bazzite, o modo `kernel` pode não aplicar a curva de tensão. Na placa testada, com
`smu`, não houve nenhum timeout de SMU nem reset de GPU em 7 boots seguidos. Recomendação: mantenha
`smu`, mas **evite ferramentas que leem os sensores da GPU muitas vezes por segundo** (o painel deste
repositório faz uma leitura por segundo).

## Clock que aparece errado

Com o governor ativo, o `pp_dpm_sclk` e o MangoHud podem mostrar um clock da GPU que não é o real
(ex.: "55 MHz"). O governor ajusta o clock pelo SMU, por fora do controle normal do driver.
