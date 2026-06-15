# Electoral Delta: FPTP vs. PR Analysis Engine

Electoral Delta is a data-driven civic tech platform designed to quantitatively analyze and visualize the "wasted vote" phenomenon inherent in India's First-Past-The-Post (FPTP) electoral system. 

By ingesting and analyzing historical election data from the Election Commission of India (2014, 2019, and 2024), the platform contrasts real-world FPTP outcomes with a mathematically simulated Proportional Representation (PR) model using the D'Hondt method. It tracks systemic distortions using established political science metrics like the Gallagher Index of electoral disproportionality.

## Why This Was Made

This project was built to empirically evaluate how plurality voting thresholds can unintentionally distort democratic representation. Under FPTP, a candidate only needs a single vote margin over their closest competitor to secure institutional representation, meaning millions of votes cast for losing candidates are effectively "wasted." This can lead to massive regional imbalances and a severe discrepancy between the popular vote share and the final legislative composition.

The goal of Electoral Delta is to decouple complex political science algorithms from academic papers and translate them into an interactive, accessible dashboard. It allows anyone to visually explore the structural trade-offs between **"Stability"** (the decisive majorities often produced by FPTP) and **"Representation"** (the highly equitable, but often coalition-reliant nature of PR).

### Inspiration
This project was initially sparked by:
[[THE YOUTUBE VIDEO](https://youtu.be/-gy78kmy0Jg?si=fxobUtaev-g_D1bI)]

## Architecture

- **Frontend:** Next.js, TailwindCSS, Recharts, and Lucide Icons for a premium, interactive "scrollytelling" experience.
- **Backend:** FastAPI and SQLAlchemy (SQLite) for high-throughput mathematical simulations and data aggregations.
- **Data Ingestion:** Custom Python scripts to clean and ingest raw Kaggle/ECI datasets into a normalized database schema.


The data -  https://docs.google.com/document/d/1klk1JZVG1jwthK6mtHtziEaGbw05u1kWsxAeLC9AjxE/edit?usp=sharing

<img width="1756" height="331" alt="Screenshot 2026-06-15 185404" src="https://github.com/user-attachments/assets/f09bdc0d-d804-4a9e-91c6-fee26ef21a86" />
<img width="856" height="314" alt="Screenshot 2026-06-15 185345" src="https://github.com/user-attachments/assets/cf979bd1-60d0-47a1-b191-3f04b8976345" />
<img width="848" height="329" alt="Screenshot 2026-06-15 185304" src="https://github.com/user-attachments/assets/c86b8403-2af3-414e-adec-58e5ebc6518a" />
<img width="1801" height="730" alt="Screenshot 2026-06-15 185236" src="https://github.com/user-attachments/assets/00f7878d-933c-4eb4-a9b1-1f61b918766b" />
<img width="1800" height="725" alt="Screenshot 2026-06-15 185222" src="https://github.com/user-attachments/assets/6d0c0a41-82e9-400d-be83-896e504f5432" />
<img width="1807" height="728" alt="Screenshot 2026-06-15 185200" src="https://github.com/user-attachments/assets/7d7ae493-e63f-44ad-91e9-aa69e9ff54e1" />
