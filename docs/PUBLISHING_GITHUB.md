# Guia de Publicação no GitHub

Siga estes passos dentro da pasta `open-embroidery-reader/` (não na raiz do sistema completo, para não expor `.env`, banco de dados ou arquivos de clientes).

## 1. Inicializar repositório Git isolado

```powershell
cd open-embroidery-reader
git init
git add .
git status
```

Confirme no `git status` que aparecem apenas:
- `README.md`
- `CONTRIBUTING.md`
- `LICENSE`
- `requirements.txt`
- `.gitignore`
- `python/embroidery_reader.py`
- `web-viewer/EmbroideryViewer3D.jsx`
- `web-viewer/StitchSimulatorPlayer.jsx`
- `tests/test_embroidery_reader.py`
- `docs/PUBLISHING_GITHUB.md` (opcional — pode manter ou remover antes do commit)

## 2. Primeiro commit e push

Crie um repositório vazio no GitHub (sem README/LICENSE para evitar conflito) e execute:

```powershell
git commit -m "feat: initial open-source embroidery reader and 3D viewer"
git branch -M main
git remote add origin https://github.com/SEU_USUARIO/open-embroidery-reader.git
git push -u origin main
```

## 3. Recomendações após publicar

- Adicione tópicos no repositório GitHub: `embroidery`, `pyembroidery`, `dst`, `pes`, `jef`, `threejs`, `react`.
- Caso queira CI automático, adicione um workflow em `.github/workflows/tests.yml` rodando `pytest tests/ -v`.
