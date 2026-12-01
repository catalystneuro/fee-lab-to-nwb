"""Imaging extractor for the Kiloscope AVI files of the Fee lab."""

from pathlib import Path

import cv2
import numpy as np
from roiextractors import ImagingExtractor


def convert_rgb_frame_to_grayscale(rgb_frame: np.ndarray) -> np.ndarray:
    """
    Convert an RGB frame to grayscale using the custom conversion of color channels
    specified by the Fee lab: green * 8 + blue / 8. The data type of the resulting
    grayscale frame is uint16.
    """
    green_color_data = rgb_frame[..., 1].astype(np.uint16)
    blue_color_data = rgb_frame[..., 2].astype(np.uint16)
    gray_frame = (green_color_data * 8) + (blue_color_data / 8)
    return gray_frame.astype(np.uint16)


class ScherrerOphysImagingExtractor(ImagingExtractor):
    """Extractor for reading a single AVI file from the Fee lab imaging data."""

    extractor_name = "ScherrerOphysImaging"

    def __init__(self, file_path: str | Path):
        super().__init__()
        self.file_path = str(file_path)

        video_capture = cv2.VideoCapture(self.file_path)
        assert video_capture.isOpened(), f"Could not open '{self.file_path}'."
        self._num_samples = int(video_capture.get(cv2.CAP_PROP_FRAME_COUNT))
        num_rows = int(video_capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
        num_columns = int(video_capture.get(cv2.CAP_PROP_FRAME_WIDTH))
        self._image_shape = (num_rows, num_columns)
        self._sampling_frequency = float(video_capture.get(cv2.CAP_PROP_FPS))
        video_capture.release()

    def get_series(self, start_sample: int | None = None, end_sample: int | None = None) -> np.ndarray:
        start_sample = start_sample if start_sample is not None else 0
        end_sample = end_sample if end_sample is not None else self._num_samples

        series = np.empty(shape=(end_sample - start_sample, *self._image_shape), dtype=np.uint16)
        video_capture = cv2.VideoCapture(self.file_path)
        video_capture.set(cv2.CAP_PROP_POS_FRAMES, start_sample)
        for sample_index in range(end_sample - start_sample):
            success, bgr_frame = video_capture.read()
            assert success, f"Could not read frame {start_sample + sample_index} from '{self.file_path}'."
            # OpenCV returns the channels in blue, green, red order
            series[sample_index] = convert_rgb_frame_to_grayscale(bgr_frame[..., ::-1])
        video_capture.release()

        return series

    def get_image_shape(self) -> tuple[int, int]:
        return self._image_shape

    def get_num_samples(self) -> int:
        return self._num_samples

    def get_sampling_frequency(self) -> float:
        return self._sampling_frequency

    def get_native_timestamps(
        self, start_sample: int | None = None, end_sample: int | None = None
    ) -> np.ndarray | None:
        # The AVI files do not carry timestamps, the acquisition times are in the accompanying CSV file.
        return None
