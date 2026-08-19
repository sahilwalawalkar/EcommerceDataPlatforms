# Power BI extracts

This folder contains local CSV extracts used by the Power BI semantic model. Extracts are ignored by Git to keep the repository lightweight.

The project owner can regenerate these files from PostgreSQL using the Power BI export workflow. Other users must place the extracts here and update the `DataFolder` Power Query parameter when the repository is stored at a different filesystem location.
