# Analytics Engine Module

## 功能说明
- 高性能 C++ FFT 扩展，将时序信号转为频谱数据
- Isolation Forest 算法计算时空拓扑下的设备异常度评分
- 支持多设备并行分析

## C++ FFT 扩展

### 编译
```bash
python setup.py build_ext --inplace
```

### 使用
```python
import fft_ext
import numpy as np

signal = np.random.rand(1024)
magnitudes = fft_ext.fft_magnitude(signal.tolist())
freqs = fft_ext.fft_frequencies(1024, 1000)
```

## 异常检测
- 孤立森林 (Isolation Forest) 算法
- 支持时空特征融合
- 三级异常等级：normal / warning / critical
