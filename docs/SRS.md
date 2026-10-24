# articles-hydrogate-streamflow
```markdown
# aeticles-hydrogate-streamflow.md

## SRS — هیدروگیت: پیش‌بینی جریان رودخانه

### 1. Introduction
- **Purpose:** تعریف بنچمارکی برای پیش‌بینی چندروزه‌ی جریان رودخانه با ویژگی‌های تأخیری و فصلی، و آزمایش اثر «دروازه‌ی وضعیت هیدروگراف».
- **Scope:** پیش‌بینی ۷ روزه برای پنج رودخانه‌ی عمومی USGS (یا داده‌ی مصنوعی معادل)، مقایسه‌ی مدل سراسری با مدل دروازه‌ای.
- **Definitions:** Persistence، hydrograph state (rising/receding/stable)، gating، RMSE، NSE.

### 2. Overall Description
- **Product Functions:** پیش‌پردازش سری زمانی، ساخت ویژگی‌های تأخیری، آموزش مدل سراسری، آموزش دروازه‌بند، ارزیابی و گزارش مقایسه‌ای.
- **User Characteristics:** پژوهشگر هیدرولوژی با دانش پایتون و مفاهیم سری زمانی.
- **Constraints:** داده‌ی عمومی USGS یا داده‌ی مصنوعی؛ بدون نیاز به داده‌ی محرمانه.
- **Assumptions:** سری‌های جریان روزانه با کیفیت کافی برای آموزش مدل موجود است.

### 3. Specific Requirements
- **Functional:**
  - FR-01: بارگذاری سری زمانی جریان (CSV با ستون‌های date, streamflow).
  - FR-02: ساخت ویژگی‌های تأخیری (lag 1..L) و ویژگی‌های فصلی (sin/cos روز سال).
  - FR-03: برچسب‌گذاری وضعیت هیدروگراف بر اساس شیب محلی (میانگین متحرک ۳ روزه): صعودی، فروکش، پایدار.
  - FR-04: آموزش مدل سراسری (مثلاً Gradient Boosting) برای پیش‌بینی ۷ روزه.
  - FR-05: آموزش دروازه‌بند سخت: یک مدل جداگانه برای هر وضعیت، با انتخاب مدل بر اساس وضعیت روز جاری.
  - FR-06: مقایسه‌ی RMSE و NSE مدل سراسری، persistence، و مدل دروازه‌ای.
  - FR-07: گزارش نتیجه‌ی منفی در صورت بدتر بودن دروازه‌بند.
- **External Interfaces:** ورودی CSV؛ خروجی CSV با پیش‌بینی‌ها و متریک‌ها.
- **Performance:** آموزش و ارزیابی برای ۵ ایستگاه در کمتر از ۲ دقیقه.
- **Design Constraints:** پایتون، pandas، scikit-learn.

### 4. قابلیت ثبت اختراع و نوآوری پیشنهادی
- **ارزیابی اولیه:** قابلیت ثبت اختراع **پایین**. استفاده از gating در پیش‌بینی رواناب و جریان در پتنت‌های موجود دیده می‌شود. نتیجه‌ی منفی دروازه‌ی سخت نیز ارزش ثبت اختراع را کاهش می‌دهد.
- **نوآوری پیشنهادی برای SRS (در صورت تمایل به ادامه):** جایگزینی دروازه‌ی سخت با **«دروازه‌ی نرم فازی»** که به‌جای انتخاب یک مدل، ترکیبی وزن‌دار از خروجی مدل‌های تخصصی هر وضعیت را با وزن‌های پیوسته (بر اساس تعلق فازی به هر وضعیت) تولید می‌کند. این می‌تواند به‌عنوان یک بهبود روشی در SRS توصیف شود، اما همچنان ثبت اختراع آن بعید است.
- **اقدام لازم:** تمرکز SRS بر **بازتولیدپذیری بنچمارک و مستندسازی نتیجه‌ی منفی** باشد، نه ادعای ثبت اختراع.

---

## پیوست: کد تولید داده مصنوعی

```python
#!/usr/bin/env python3
"""تولید سری زمانی جریان رودخانه مصنوعی برای HydroGate."""
import numpy as np
import pandas as pd
import os

def generate_streamflow(n_days=365 * 4, seed=42):
    rng = np.random.default_rng(seed)
    t = np.arange(n_days)

    # مؤلفه فصلی
    seasonal = 20 + 15 * np.sin(2 * np.pi * t / 365 - np.pi / 2)

    # رویدادهای بارش تصادفی (پالس نمایی)
    rain = np.zeros(n_days)
    for _ in range(n_days // 30):
        start = rng.integers(0, n_days - 10)
        length = rng.integers(1, 5)
        rain[start:start + length] += rng.exponential(scale=10, size=length)

    # پاسخ آبخوان (کانولوشن با هسته نمایی)
    kernel = np.exp(-np.arange(20) / 5.0)
    baseflow = np.convolve(rain, kernel, mode="full")[:n_days]

    # نویز
    noise = rng.normal(0, 2, n_days)
    flow = seasonal + baseflow + noise
    flow = np.maximum(flow, 0.1)  # جریان غیرمنفی

    dates = pd.date_range("2020-01-01", periods=n_days, freq="D")
    return pd.DataFrame({"date": dates, "streamflow": flow})

if __name__ == "__main__":
    out_dir = "data/hydrogate"
    os.makedirs(out_dir, exist_ok=True)
    for i in range(1, 6):
        df = generate_streamflow(seed=100 + i)
        df.to_csv(f"{out_dir}/station_{i}.csv", index=False)
    print(f"۵ ایستگاه مصنوعی در {out_dir} تولید شد.")
