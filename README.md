# Movie Script Research

## Datasets

*For the sake of preserving space the datasets used are not included in the git repository*

**Movie script dataset**:

- original source: imsdb.com
- download from: <https://github.com/AdeboyeML/Film_Script_Analysis/>
- location: datasets_download\Films

**Movie script metdata**:

- source: imsdb.com
- scraped with scrape_imsdb_metadata.py
- location: datasets_scraped\imsdb-metadata-dataset

**Movie info dataset**:

- original source: imdb.com
- downloaded from: <https://www.kaggle.com/datasets/ashirwadsangwan/imdb-dataset>
- location: datasets_download\imdb-dataset

**Box office dataset**:

- original source: BoxOfficeMojo
- downloaded from: <https://www.kaggle.com/datasets/harios/box-office-data-1984-to-2024-from-boxofficemojo>
- location: datasets_download\box-office-dataset

## Metadata Scraping

As the script dataset did not include metadata like release year and genres, it is scraped separately. This data is needed to better combine the scripts and the IMDb data.

The scraper can be run from the terminal:

```shell
python.exe scrape_imsdb_metadata.py --output datasets_scraped/imsdb-metadata-dataset/imsdb_movie_metadata.csv
```
