# Changelog

## 2.0.1

- Уточнены диагностика и рекомендации при несовместимости PyTorch с видеокартой.
- Служебная нода загрузки 3D-просмотрщика перенесена внутрь подграфа.
- Improved diagnostics and guidance when PyTorch is incompatible with the graphics card.
- Moved the internal 3D viewer loader node into the subgraph.

## 2.0.0

- Install и Check сверяют запущенный экземпляр, проверяют GPU, ноды и модели и формируют диагностический отчёт.
- Загрузка моделей проверяет SHA-256 и поддерживает докачку. Uninstall сверяет журнал владения и состояние файлов перед перемещением в Корзину.
- Install and Check identify the running instance, verify its GPU, nodes and models, and write a diagnostic report.
- Model downloads check SHA-256 and support resuming. Uninstall checks ownership and file integrity before recycling.

## 1.4.0 — 2026-11-16

- Первый публичный выпуск: workflow 3D-Gen_TripoSplat, 3D-Gen_Trellis, 3D-Gen_Pixal_MV; установщик (Install.bat / Check.bat / Uninstall.bat): выбор workflow, ноды, модели с докачкой, проверка, удаление всего установленного; инструкция установки вручную.
- First public release: workflows 3D-Gen_TripoSplat, 3D-Gen_Trellis, 3D-Gen_Pixal_MV; installer (Install.bat / Check.bat / Uninstall.bat): workflow choice, nodes, models with resume, check, removal of everything installed; manual install guide.
