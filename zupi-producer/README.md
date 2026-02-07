# Zupi Producer 🎬🤖

O **Produtor de Cinema do Zupi** é um agente local que, com 1 comando, gera:

- Pasta do episódio
- Snapshots (prompts de imagem)
- Prompts de animação (Veo 3)
- Roteiro/planilha de timing (metadata)
- (Opcional) script de FFmpeg para juntar clips

> **Nota:** como o Veo 3 nem sempre possui API pública aberta, o MVP gera tudo “pré‑pronto” para colar no Veo.

## Estrutura

```
zupi-producer/
  README.md
  requirements.txt
  zupi_producer.py
  /bible/
    style_lock.txt
    character.yaml
    world.yaml
    animation_rules.yaml
  /templates/
    adventure_light.yaml
  /output/
    (episódios gerados aqui)
```

## Instalação

```bash
pip install -r requirements.txt
```

## Rodando

```bash
python zupi_producer.py create --template templates/adventure_light.yaml
```

Exemplo de saída:

```
output/
  zupi_e_o_milho_perdido_20260207_103012/
    snapshots_prompts/
      01_discover.txt ...
    animation_prompts/
      01_discover.txt ...
    metadata.json
    join_clips.sh
```

## Fluxo no Veo 3

1. **Snapshots**: use `snapshots_prompts/01_*.txt` para gerar a imagem base.
2. **Animação**: use `animation_prompts/01_*.txt` para gerar o clipe.
3. Exporte os clips como `clips/01_discover.mp4`, etc.
4. Se quiser juntar tudo:

```bash
cd output/SEU_EPISODIO/
./join_clips.sh
```

## Próximo upgrade

Se você tiver um endpoint/API do Veo, dá para automatizar o envio de prompts, download dos vídeos e montagem do episódio final.
