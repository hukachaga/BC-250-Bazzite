# 4. Emulador de PS5: KytyPS5-Native

O [KytyPS5-Native](https://github.com/superkeka/KytyPS5-Native) roda jogos de PS5 com o trabalho da
GPU **nativo** na BC-250. Isso é possível porque a BC-250 usa o mesmo APU do PS5 ("Oberon", gfx1013).
Não distribui jogos nem firmware: use só arquivos que você obteve legalmente.

## Qual versão usar

| Versão | Para quem | Steam / modo console | Atualização |
|---|---|---|---|
| **Plugin Decky** de [superkeka/KytyPS5-Native](https://github.com/superkeka/KytyPS5-Native/releases) (`KytyPS5-Native-*-Decky.zip`) | **Recomendado no Bazzite em modo console** | Coloca cada jogo na Steam como "Jogo (PS5)"; menu no jogo pelo botão PS/Xbox ou F10; página por jogo com patches e opções | O plugin se atualiza sozinho |
| **AppImage nightly** de [MastaG/KytyPS5-Native](https://github.com/MastaG/KytyPS5-Native/releases) (`bc250-nightly-*`) | Quem quer as correções mais novas (galho `bc250`, vários builds por dia) | `--add-shortcuts <pasta>` cria os atalhos na Steam (coleção "KytyPS5") | Manual: baixar de novo |

As duas instalam o mesmo helper de sistema (`kyty-lodhw`, em `/var/usrlocal/bin` no Bazzite, com a
unidade `/etc/systemd/system/kyty-lodhw.service`): quem instalar por último substitui o da outra.
Dá para ter as duas. Se voltar a usar o AppImage depois do plugin, rode de novo
`--install-helper` nele, para o helper bater com a versão do emulador que você está usando.

## Requisitos (valem para as duas)

| Requisito | Como | Conferir |
|---|---|---|
| VRAM de 512 MB na BIOS | já é o padrão comum; em BIOS sem o menu, o [bc250_memcfg](https://github.com/fanoush/bc250_memcfg) muda sem gravar BIOS | `mem_info_vram_total` = 536870912 |
| GTT de 14 GiB | karg `ttm.pages_limit=3670016` (sem ele, jogos com mais de 8 GiB travam carregando) | `/sys/module/ttm/parameters/pages_limit` |
| Agendador e VM do amdgpu | kargs `amdgpu.sched_policy=2 amdgpu.vm_update_mode=0 amdgpu.cwsr_enable=0` | `/sys/module/amdgpu/parameters/*` |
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

## Opção A: plugin Decky (modo console)

1. Decky Loader instalado (o Bazzite já costuma trazer) → configurações do Decky → **ative o modo
   desenvolvedor**.
2. Baixe o `KytyPS5-Native-*-Decky.zip` da release **estável** mais recente do superkeka (as `nightly-*` são de teste) e confira o SHA-256 que aparece na página da release.
3. Decky → Desenvolvedor → **Instalar plugin de arquivo ZIP**.
4. No plugin: *Kernel config* → *Apply and reboot* (se você já fez os kargs acima, ele só confere),
   depois *Install*, depois escolha a **pasta dos jogos**.

Os jogos aparecem na biblioteca da Steam, em "Não-Steam", como "Nome do jogo (PS5)".

## Opção B: AppImage (MastaG)

```bash
mkdir -p ~/Applications ~/Games/PS5
# baixe KytyPS5-Native-x86_64.AppImage e o .sha256 da release bc250-nightly mais recente
cd ~/Applications && sha256sum -c KytyPS5-Native-x86_64.AppImage.sha256
chmod +x KytyPS5-Native-x86_64.AppImage

./KytyPS5-Native-x86_64.AppImage --install-helper   # pede a senha: instala o kyty-lodhw
./KytyPS5-Native-x86_64.AppImage --doctor           # confere tudo
./KytyPS5-Native-x86_64.AppImage --install-desktop  # entrada no menu de aplicativos
```

**Colocar na Steam:**

- **Cada jogo** (melhor para o modo console): com os jogos em `~/Games/PS5`, rode
  `./KytyPS5-Native-x86_64.AppImage --add-shortcuts ~/Games/PS5`. Ele fecha e reabre a Steam e cria a
  coleção "KytyPS5" com a arte dos jogos. Use `--dry-run` para ver antes e `--prune` para tirar jogos
  que você apagou. Rode de novo sempre que adicionar jogos.
- **Só o launcher:** no modo desktop, Steam → *Adicionar um jogo* → *Adicionar jogo não-Steam* →
  *KytyPS5-Native* (aparece depois do `--install-desktop`).

Deixe o AppImage sempre no mesmo caminho: os atalhos da Steam apontam para ele.

## O aviso do `--doctor` no Bazzite

```
WARN  kernel not known to have explicit sync (AMDGPU_VM_EXPLICIT_SYNC)
```

O kernel do Bazzite não tem esse recurso (o do SteamOS e o `linux-cachyos-bc250` têm). Os jogos
rodam, mas podem dar **pequenos travamentos enquanto carregam dados**. Só a troca de kernel resolve.
O resto do `--doctor` deve sair `ok`. A linha "the driver reports 24 compute units" é esperada (as 40
CUs são liberadas depois do boot, capítulo 3).

## Cache de shaders (menos engasgo da 2ª vez em diante)

Por padrão o Kyty recompila os shaders a cada sessão (`Shader cache: loaded 0 programs` no log), e por
isso objetos aparecem atrasados e o jogo engasga nos mesmos lugares sempre. A opção `--shader-cache`
guarda o que foi compilado entre uma sessão e outra.

O script do plugin (`kytyps5-run.sh`) não repassa opções extras do atalho da Steam, então ela precisa ir
no próprio script:

```bash
f=~/.local/share/KytyPS5-Native/kyty/kytyps5-run.sh
cp -n "$f" ~/kytyps5-run.sh.original
sed -i "s/--skip-notice-screen /--skip-notice-screen --shader-cache /" "$f"
```

Uma atualização do plugin substitui o script: rode o `sed` de novo depois de atualizar. Confira se
funcionou no log do jogo (`~/.local/share/KytyPS5-Native/logs/<ID>.log`): na 2ª sessão a linha
`Shader cache: loaded …` passa a mostrar programas carregados.

## O que esperar de jogos pesados

Na BC-250 o Kyty roda o código do jogo direto na GPU (é praticamente o mesmo chip do PS5), mas não é
idêntico, e isso aparece nos logs:

- `fragmentShaderBarycentric is unavailable … Some games may render incorrectly` — recurso que a GPU da
  BC-250 não expõe.
- `native shader scan: … error unknown-opcode MIMG:0xa0` — instruções de imagem que o Kyty ainda não
  trata. Objetos e personagens desenhados por esses shaders podem faltar ou sair errados.
- `native watch: GPU page fault … exit 70` — a GPU leu um endereço que o emulador não mapeou; o
  watchdog do Kyty fecha o jogo com segurança e você volta para a Steam. É bug do emulador, não da
  BC-250.

Nada disso se resolve com ajuste: depende de versões novas do Kyty. Se o problema for a **máquina
inteira congelar** (nada responde, precisa religar), veja o capítulo 7.
