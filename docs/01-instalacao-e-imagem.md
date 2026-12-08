# 1. Instalação e imagem

## Qual imagem

A BC-250 precisa de ajustes que o Bazzite comum não traz. Este guia usa a imagem da comunidade
**[62fixolab/Latest-Bazzite-AMD-BC-250-Patched-Images](https://github.com/62fixolab/Latest-Bazzite-AMD-BC-250-Patched-Images)**:

```
ghcr.io/62fixolab/bazzite-bc250-patched-deck-40cu:latest
```

- Variante `deck`: entra direto no **modo console** (Gaming Mode / gamescope), como um Steam Deck.
- Traz as ferramentas de 40 CUs em tempo de execução (UMR + `bc250-cu-live-manager`) e as receitas
  `ujust bc250-cu-*`.
- **Importante:** apesar do nome "patched-40cu", o kernel dela **não** tem o patch de driver
  `amdgpu.bc250_cc_write_mode`. Se esse karg estiver na sua linha de boot, o kernel responde
  `unknown parameter 'bc250_cc_write_mode' ignored`. É inofensivo. As 40 CUs vêm pelo UMR depois do
  boot (capítulo 3).

## Rebase a partir de um Bazzite já instalado

```bash
rpm-ostree rebase ostree-image-signed:docker://ghcr.io/62fixolab/bazzite-bc250-patched-deck-40cu:latest
systemctl reboot
```

## Ferramentas da BC-250 que este guia assume

Na placa testada, elas foram instaladas pelo
[BC250 Control Center](https://github.com/movacx/bc250-control-center) (pacote local
`bc250-control-center`), que cria e mantém:

| Serviço | Faz |
|---|---|
| `bc250-core-unlock.service` | destrava os 8 núcleos (capítulo 2) |
| `bc250-smu-oc.service` | teto de boost, undervolt e limite de temperatura da CPU |
| `cyan-skillfish-governor-smu.service` | clock e tensão da GPU conforme a carga |
| `bc250-cu-live-manager.service` | 40 CUs depois do boot |
| `bc250-persistence-recovery.service` + mount `/var/lib/bc250-control` | mantém os scripts entre atualizações |

O plugin Decky **BC250 Quick Access** controla as mesmas coisas pelo menu rápido do modo console.

## Deploys fixados: o seu botão de "voltar"

O Bazzite guarda os sistemas anteriores (deploys). Antes de qualquer mudança grande:

```bash
rpm-ostree status            # o * é o que está rodando
sudo ostree admin pin 0      # fixa o deploy atual: ele nunca é apagado
```

Se uma atualização der problema: escolha o deploy anterior no **menu de boot** ou rode
`rpm-ostree rollback && systemctl reboot`.

Fixe só o que vale a pena (um ou dois deploys bons). Para desfixar um antigo:
`sudo ostree admin pin --unpin <índice>` (o índice aparece no `rpm-ostree status`).
