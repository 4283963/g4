#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include <pybind11/complex.h>
#include <pybind11/numpy.h>
#include "hilbert.cpp"

namespace py = pybind11;

PYBIND11_MODULE(hilbert_ext, m) {
    m.doc() = "Hilbert Transform and Envelope Demodulation module implemented in C++";
    
    m.def("hilbert_transform", &hilbert_transform,
          "Compute Hilbert transform of input signal",
          py::arg("input"));
    
    m.def("envelope_detection", &envelope_detection,
          "Compute envelope of input signal using Hilbert transform",
          py::arg("input"));
    
    m.def("detrend", &detrend,
          "Remove linear trend from signal",
          py::arg("input"));
    
    m.def("bandpass_filter", &bandpass_filter,
          "Apply bandpass filter to signal using FFT",
          py::arg("input"),
          py::arg("low_freq"),
          py::arg("high_freq"),
          py::arg("sampling_rate"));
    
    m.def("compute_rms_sliding_window", &compute_rms_sliding_window,
          "Compute RMS values using sliding window",
          py::arg("input"),
          py::arg("window_size"),
          py::arg("overlap") = 50);
    
    py::class_<EnvelopeSpectrumResult>(m, "EnvelopeSpectrumResult")
        .def_readwrite("frequencies", &EnvelopeSpectrumResult::frequencies)
        .def_readwrite("envelope_spectrum", &EnvelopeSpectrumResult::envelope_spectrum)
        .def_readwrite("envelope_signal", &EnvelopeSpectrumResult::envelope_signal)
        .def_readwrite("fault_features", &EnvelopeSpectrumResult::fault_features);
    
    m.def("envelope_spectrum_analysis", &envelope_spectrum_analysis,
          "Perform envelope spectrum analysis for fault detection",
          py::arg("input"),
          py::arg("sampling_rate"),
          py::arg("low_cutoff") = 500.0,
          py::arg("high_cutoff") = 5000.0,
          py::arg("max_fault_features") = 10);
}
