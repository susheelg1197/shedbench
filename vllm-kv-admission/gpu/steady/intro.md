# How much memory should vLLM reserve? Steady arrivals

**What to do (Google Colab, free)**
1. Click **Runtime > Change runtime type**, choose **T4 GPU**, click **Save**.
2. Click **Runtime > Run all**. If Colab warns that it did not write this notebook, choose **Run anyway**.
3. Keep the tab open and the computer awake. One session takes about 95 minutes, at most about 105. If the browser asks to allow several downloads, click **Allow**.
4. When the last cell prints **DONE**, send back this one file: **`admission_gpu_steady_results.zip`**. A copy downloads after each repetition.

**There are two halves.** The first session measures chat lengths. A second session, on any day, measures long lengths. Each half is complete on its own. For the second half click **Run all** again; on a new machine, first drag the last zip into the Files panel.

**If it stops**
- A red message that starts with **STOP** says what is wrong and what to do.
- If the connection drops, click **Run all** again. Finished runs are kept and skipped.
- If Colab gave you a new machine, first drag your last downloaded `admission_gpu_steady_results.zip` into the Files panel, then click **Run all**. It continues from there.

No account key, token or payment is needed. Nothing is uploaded anywhere.

**What it does.** Requests arrive over time (Poisson) at 0.85, 1.0 and 1.4 times what the default setting sustains. It compares the default, a 2% and a 5% watermark, and full reservation at an exact limit. 33 runs of at most 155 seconds for each half, three seeds, same arrivals for every setting.
