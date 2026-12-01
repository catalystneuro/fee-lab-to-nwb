"""Imaging interface for the Kiloscope AVI files of the Fee lab."""

from pathlib import Path

from neuroconv.datainterfaces.ophys.baseimagingextractorinterface import (
    BaseImagingExtractorInterface,
)
from roiextractors import MultiImagingExtractor

from .scherrerophysimagingextractor import ScherrerOphysImagingExtractor
from .utils import get_timestamps_from_csv, shift_timestamps_to_start_from_zero


class ScherrerOphysImagingInterface(BaseImagingExtractorInterface):
    """
    Data Interface for writing the Fee lab one-photon imaging data to NWB.

    The recording is split over consecutive AVI files that are concatenated in the order given.
    The acquisition time of each frame is read from the accompanying CSV file.
    """

    @classmethod
    def get_extractor_class(cls):
        return MultiImagingExtractor

    def __init__(
        self,
        ophys_file_paths: list[str | Path],
        timestamps_file_path: str | Path,
        verbose: bool = False,
        metadata_key: str = "scherrer_ophys",
    ):
        super().__init__(
            ophys_file_paths=ophys_file_paths,
            timestamps_file_path=timestamps_file_path,
            verbose=verbose,
            photon_series_type="OnePhotonSeries",
            metadata_key=metadata_key,
        )
        timestamps = get_timestamps_from_csv(file_path=timestamps_file_path)
        timestamps = shift_timestamps_to_start_from_zero(timestamps=timestamps)
        num_samples = self.imaging_extractor.get_num_samples()
        assert (
            len(timestamps) == num_samples
        ), f"The number of timestamps ({len(timestamps)}) does not match the number of frames ({num_samples})."
        self.imaging_extractor.set_times(times=timestamps)

    def _initialize_extractor(self, interface_kwargs: dict):
        imaging_extractors = [
            ScherrerOphysImagingExtractor(file_path=file_path) for file_path in interface_kwargs["ophys_file_paths"]
        ]
        return MultiImagingExtractor(imaging_extractors=imaging_extractors)

    def add_to_nwbfile(self, nwbfile, metadata=None, **conversion_options):
        conversion_options.setdefault("photon_series_type", "OnePhotonSeries")
        super().add_to_nwbfile(nwbfile=nwbfile, metadata=metadata, **conversion_options)
