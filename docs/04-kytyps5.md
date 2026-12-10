# 4. Emulador de PS5: KytyPS5-Native

O KytyPS5-Native roda jogos de PS5 com o trabalho da GPU **nativo** na BC-250. Isso é possível
porque a BC-250 usa o mesmo APU do PS5 ("Oberon", gfx1013). Não distribui jogos nem firmware: use só
arquivos que você obteve legalmente.

## Qual versão usar

| Versão | Para quem | Steam / modo console | Atualização |
|---|---|---|---|
| **AppImage** de [MastaG/KytyPS5-Native](https://github.com/MastaG/KytyPS5-Native/releases) (`bc250-nightly-*`, galho `bc250`) | **Usada neste guia.** Um arquivo só, lê os patches XML do PS5 ("PS Patch System"), traz ajustes por jogo (`title-defaults`) e correções diárias | `--add-shortcuts <pasta>` cria um atalho por jogo na Steam (coleção "KytyPS5"), que abre o AppImage direto | Baixar o AppImage novo no mesmo caminho e rodar `--install-helper` de novo |
| **Plugin Decky** de [superkeka/KytyPS5-Native](https://github.com/superkeka/KytyPS5-Native/releases) (`KytyPS5-Native-*-Decky.zip`) | Alternativa com página por jogo no menu rápido | Cria os atalhos pelo próprio plugin | O plugin se atualiza sozinho |

Use **uma das duas**, não as duas juntas: as duas instalam o mesmo helper de sistema (`kyty-lodhw`,
em `/var/usrlocal/bin` no Bazzite), e quem instalou por último substitui o da outra. Na versão
estável do plugin testada aqui, os patches só eram lidos em JSON: os arquivos XML de patch do PS5
(como os da comunidade) **não eram aplicados**. Esse foi o motivo da troca para o AppImage.

## Requisitos

| Requisito | Como | Conferir |
|---|---|---|
| VRAM de 512 MB na BIOS | já é o padrão comum; em BIOS sem o menu, o [bc250_memcfg](https://github.com/fanoush/bc250_memcfg) muda sem gravar BIOS | `mem_info_vram_total` = 536870912 |
| GTT de 14 GiB | karg `ttm.pages_limit=3670016` (sem ele, jogos com mais de 8 GiB travam carregando) | `/sys/module/ttm/parameters/pages_limit` |
| Agendador e VM do amdgpu | kargs `amdgpu.sched_policy=2 amdgpu.vm_update_mode=0 amdgpu.cwsr_enable=0` (sem eles: tela preta) | `/sys/module/amdgpu/parameters/*` |
| Grupo `render` | acesso a `/dev/kfd` | `id -nG` |

As etapas 4 e 5 do `scripts/bc250-bazzite-setup.sh` fazem os kargs e o grupo. À mão:

```bash
sudo rpm-ostree kargs --append-if-missing=ttm.pages_limit=3670016 \
  --append-if-missing=amdgpu.sched_policy=2 --append-if-missing=amdgpu.vm_update_mode=0 \
  --append-if-missing=amdgpu.cwsr_enable=0
# grupo render: no Bazzite ele vem em /usr/lib/group e precisa ir para /etc/group antes do usermod
grep -q '^render:' /etc/group || grep '^render:' /usr/lib/group | sudo tee -a /etc/group
sudo usermod -aG render "$USER"
systemctl reboot
```

## Instalar o AppImage

```bash
mkdir -p ~/Applications ~/Games/PS5
cd ~/Applications
# baixe KytyPS5-Native-x86_64.AppImage e o .sha256 da release bc250-nightly mais recente
sha256sum -c KytyPS5-Native-x86_64.AppImage.sha256     # tem de dar OK
chmod +x KytyPS5-Native-x86_64.AppImage

./KytyPS5-Native-x86_64.AppImage --install-helper   # pede a senha: helper kyty-lodhw + grupo render
./KytyPS5-Native-x86_64.AppImage --doctor           # confere tudo
```

O `--install-helper` também desliga o "shrinker" do zswap (`/etc/tmpfiles.d/kytyps5-zswap.conf`),
para o emulador não esperar pelo disco. Deixe o AppImage **sempre no mesmo caminho**: os atalhos da
Steam apontam para ele.

## Colocar os jogos na Steam (modo console)

Com os jogos em `~/Games/PS5` (um `.zar` ou uma pasta com `eboot.bin`):

```bash
./KytyPS5-Native-x86_64.AppImage --add-shortcuts ~/Games/PS5 --dry-run   # mostra o que vai fazer
./KytyPS5-Native-x86_64.AppImage --add-shortcuts ~/Games/PS5             # fecha e reabre a Steam
```

Cada jogo vira "Nome do jogo (PS5)", com capas, na coleção **KytyPS5**, e abre direto pela biblioteca,
sem passar pelo launcher. Rode de novo sempre que adicionar jogos (`--prune` tira os que você apagou).

Opções aceitas nas **opções de inicialização** do atalho, depois do caminho do jogo:

- `--console-language=17`: idioma do "PS5" (17 = português do Brasil).
- `--keep-steam`: não fecha a Steam durante o jogo (gasta 2–3 GB a mais de RAM).

## Menu do Kyty dentro do jogo

Abre com **View + Menu juntos** no controle (Select + Start), com o botão **PS/Guide** (se a Steam não
tomar o botão para ela) ou com **F10** no teclado. Direcional navega, A confirma, B volta.

No menu: patches, upscaler, geração de quadros e **Flip rate cap**. A escolha fica salva por jogo em
`~/.config/KytyPS5-Native/menu/<ID>`. Mudança de patch ou de resolução só vale depois de reiniciar o
jogo. Feche o jogo pelo menu do Kyty (saída limpa, `exit=0` no log).

Configurações por jogo, se precisar: `~/.config/KytyPS5-Native/env/<ID>` (uma `VARIÁVEL=valor` por
linha), `present-mode/<ID>` e `vblank/<ID>`.

## Patches de jogo (PS Patch System)

| Arquivo | Para quê |
|---|---|
| `~/.config/KytyPS5-Native/patches/<ID>.xml` | os patches; o AppImage copia o que ele traz na primeira vez que o jogo abre |
| `~/.config/KytyPS5-Native/patches/<ID>.xml.enabled` | os patches ligados, um nome por linha (o menu do jogo escreve aqui) |
| `.<ID>.xml.shipped` | checksum: enquanto você não editar o XML, ele acompanha as versões novas do AppImage |

Os patches só valem para a versão do jogo indicada no XML (`AppVer`). Confira no log:
`Successfully applied cheat: <nome>`.

Para forçar a cópia do arquivo que vem no AppImage:

```bash
cp ~/.local/share/KytyPS5-Native/appimage/patches/<ID>.xml ~/.config/KytyPS5-Native/patches/
```

(Quem instala o pacote do CachyOS acha o mesmo arquivo em `/usr/share/kytyps5-native/patches/`.)

> **Patch de 60 FPS e o Flip rate cap:** alguns jogos vêm com o *Flip rate cap* ligado por padrão
> (`KYTY_FLIP_RATE=1`: um quadro a cada 2 atualizações de 60 Hz = 30 fps). Com ele ligado, um patch
> de 60 FPS não aparece na tela. Desligar a trava só ajuda se a GPU tiver folga; se o jogo já cai
> abaixo de 30 sozinho, a trava em 30 dá um movimento mais uniforme.

## Saves, logs e atualização

- **Saves** de jogos abertos pela Steam: `~/.local/share/KytyPS5-Native/data/_SaveData/<ID>/`
  (troféus em `data/_Trophies/`). São arquivos comuns. Backup antes de atualizar:

  ```bash
  tar czf ~/kyty-saves-$(date +%Y%m%d-%H%M).tar.gz \
      -C ~/.local/share/KytyPS5-Native data/_SaveData data/_Trophies
  ```

- **Logs:** `~/.local/share/KytyPS5-Native/logs/<ID>.log`.
- **Atualizar:** guarde o AppImage atual com outro nome (`.anterior`), baixe o novo no mesmo caminho,
  confira o SHA-256 e rode `--install-helper`. Se a versão nova der problema, volte o `.anterior`
  para o nome original e rode `--install-helper` nele.

## O aviso do `--doctor` no Bazzite

```
WARN  kernel not known to have explicit sync (AMDGPU_VM_EXPLICIT_SYNC)
```

O kernel do Bazzite não tem esse recurso (o do SteamOS e o `linux-cachyos-bc250` têm). O log também
mostra `no EOP interrupts for tracker points (needs KFD and the patched amdgpu)`: sem o driver
modificado do MastaG, o Kyty consulta a GPU em vez de esperar a interrupção de fim de quadro. Os
jogos rodam; só a troca de kernel resolve os dois. A linha "the driver reports 24 compute units" é
esperada (as 40 CUs são liberadas depois do boot, capítulo 3).

## Cache de shaders: não faz diferença no modo native

O Kyty tem a opção `--shader-cache`, mas no modo *native* da BC-250 o cache fica vazio, e isso é o
esperado: os shaders do PS5 rodam **direto na GPU** (é o mesmo chip), sem tradução. Não há o que
guardar.

## O que esperar de jogos pesados

Na BC-250 o Kyty roda o código do jogo direto na GPU, mas o chip não é idêntico ao do PS5, e isso
aparece nos logs:

- `fragmentShaderBarycentric is unavailable … Some games may render incorrectly`: recurso que a GPU da
  BC-250 não expõe.
- `native shader scan: … error unknown-opcode MIMG:0xa0`: instruções de imagem que o Kyty ainda não
  trata. Objetos e personagens desenhados por esses shaders podem faltar ou sair errados.
- `native watch: GPU page fault … exit 70`: a GPU leu um endereço que o emulador não mapeou; o
  watchdog do Kyty fecha o jogo com segurança e você volta para a Steam. É bug do emulador, não da
  BC-250.

Nada disso se resolve com ajuste: depende de versões novas do Kyty. Se o problema for a **máquina
inteira congelar** (nada responde, precisa religar), veja o capítulo 7.

Referência na BC-250 deste guia: um jogo de mundo aberto pesado rodou a **30 fps estáveis** em
1080p por sessões de quase 30 minutos (24–30 quadros novos por segundo do jogo, sem travar), com a
GPU em 1850 MHz e 40 CUs.
