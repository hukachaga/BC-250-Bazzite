# BC-250 + Bazzite: guia de otimização

Guia prático para quem instalou (ou vai instalar) o **Bazzite** na **AMD BC-250** e quer a placa
redonda para jogar no modo console: 8 núcleos, 40 CUs sem erro no boot, curva de GPU estável,
emulador de PS5 (KytyPS5-Native) e um **painel de monitoramento** para ver tudo pelo celular.

> 🇬🇧 **English summary:** a hands-on guide for running Bazzite on the AMD BC-250: 8-core unlock,
> a fix for the 40-CU service failing at boot (`UMR_INSTANCE`), the REV2 GPU voltage curve,
> KytyPS5-Native setup, cleanup/updates, known issues, and a lightweight read-only **web monitor**
> (phone/PC) for CPU, GPU, VRAM and every temperature. Docs are in Brazilian Portuguese; the scripts
> are commented.

Tudo aqui foi feito e testado numa BC-250 real (BIOS de fábrica P3.00) com a imagem
`ghcr.io/62fixolab/bazzite-bc250-patched-deck-40cu`, indo do Bazzite 44 para o 45
(kernel `7.3.6-ogc4.1`). **Cada chip é diferente:** trate tensões e clocks como ponto de partida.

![BC-250 Monitor](docs/img/monitor.png)

## Resultado

| Item | Antes | Depois |
|---|---|---|
| CPU | 8 núcleos pelo script de unlock | igual (8C/16T a cada boot) |
| 40 CUs | serviço falhava em 5 de 6 boots | aplicado em todos os boots desde a correção (3 de 3, frio e quente) |
| Curva da GPU | 1000–1800 MHz, undervolt agressivo | REV2: 400–1850 MHz, mais folga de tensão |
| KytyPS5 | não configurado | AppImage do MastaG com atalho direto na Steam, patches XML, 30 fps estáveis num jogo pesado |
| Sistema | Bazzite 44, deploys acumulados | Bazzite 45, deploy bom fixado, limpo |
| Monitoramento | só MangoHud na tela | painel web no celular/PC |

## Capítulos

1. [Instalação e imagem](docs/01-instalacao-e-imagem.md): qual imagem usar, rebase, deploys fixados.
2. [CPU: 8 núcleos e undervolt](docs/02-cpu-8-nucleos-e-undervolt.md)
3. [GPU: 40 CUs e curva REV2](docs/03-gpu-40-cus-e-curva.md) — inclui **a causa da falha das 40 CUs no boot**.
4. [Emulador de PS5 (KytyPS5-Native)](docs/04-kytyps5.md) e como colocar os jogos na Steam.
5. [Limpeza e atualização](docs/05-limpeza-e-atualizacao.md)
6. [Decky, plugins e visual de console](docs/06-decky-e-visual.md)
7. [Problemas conhecidos](docs/07-problemas-conhecidos.md): tela preta no boot, "parity error", contagem de CUs…
8. [BIOS modificada e CachyOS: vale a pena?](docs/08-bios-e-cachyos.md)
9. [Painel de monitoramento](monitor/README.md)

## Atalho: os scripts

Na BC-250 (Konsole no modo desktop, ou por SSH):

```bash
git clone https://github.com/hukachaga/BC-250-Bazzite
cd BC-250-Bazzite

bash scripts/bc250-check.sh                 # conferência, somente leitura
sudo bash scripts/bc250-bazzite-setup.sh    # ajustes; pergunta antes de cada etapa, faz backup
sudo bash scripts/bc250-teste-estabilidade.sh aplicar   # se a máquina congelar em jogo pesado (cap. 7)
bash monitor/install.sh                     # painel de monitoramento (sem sudo)
```

O `bc250-bazzite-setup.sh` faz backup em `~/bc250-setup/backup-<data>/`, pergunta **s/N** em cada
etapa e não reinicia sozinho. Leia os capítulos antes para saber o que cada etapa muda.

## Avisos importantes

- **Não aplique perfis de GPU** no plugin *BC250 Quick Access* nem no *BC250 Control Center* depois
  de colocar a curva REV2: eles sobrescrevem o `config.toml` do governor.
- **Não use "salvar tabela de boot"** (Quick Access / Control Center / `ujust bc250-cu-save-boot`)
  sem conferir depois: ele grava de novo o `UMR_INSTANCE` fixo, que faz as 40 CUs falharem no boot.
  Veja o [capítulo 3](docs/03-gpu-40-cus-e-curva.md).
- Sempre mantenha **um deploy bom fixado** (`ostree admin pin`). Se algo der errado, escolha o
  deploy anterior no menu de boot ou rode `rpm-ostree rollback`.

## Créditos

Este guia junta trabalho de muita gente da comunidade BC-250. Veja a lista completa em
[CREDITOS.md](CREDITOS.md). O desenho da placa do painel vem do
[BC250-Cockpit-Pro](https://github.com/Snk-B/BC250-Cockpit-Pro), de Davidson Braga (Snk-B), sob MIT
([THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)).

Licença deste repositório: [MIT](LICENSE). Sem garantia: mexer em tensão, clock e BIOS é por sua conta.
