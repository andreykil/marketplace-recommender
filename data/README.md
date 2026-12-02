# Источник данных

**Clickstream Data for Online Shopping** (2019), UCI Machine Learning Repository. DOI: [10.24432/C5QK7X](https://doi.org/10.24432/C5QK7X). Архив `uci_clickstream.zip` сохранён без изменений, включая описание полей. SHA-256: `de43f67460aeb49fd879cb7db3d7d654a5f83e8d6ec466820573ef8a6255a7c6`. [Страница датасета](https://archive.ics.uci.edu/dataset/553/clickstream+data+for+online+shopping) · [лицензия CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

Публикация авторов: Łapczyński M., Białowąs S. (2013). *Discovering Patterns of Users’ Behaviour in an E-shop – Comparison of Consumer Buying Behaviours in Poland and Other European Countries*. Studia Ekonomiczne, 151, 144–153.

В исходном CSV записаны клики интернет-магазина одежды для беременных за апрель–август 2008 года. Сеанс задаёт контекст просмотра. Имя посетителя в демо задаётся отдельно. Скрипт обучения переводит категории и цвета на русский, сохраняет исходные артикулы, рассчитывает соседей и считает метрики. Обработанные данные каталога и модель находятся в `model/`.
