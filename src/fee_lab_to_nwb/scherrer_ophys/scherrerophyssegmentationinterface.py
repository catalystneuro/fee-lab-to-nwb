"""Segmentation interface for the EXTRACT output of the Fee lab."""

from pathlib import Path

import numpy as np
from ndx_extract import EXTRACTSegmentation
from neuroconv.datainterfaces import ExtractSegmentationInterface
from neuroconv.tools.nwb_helpers import get_module
from pynwb import NWBFile

from .utils import get_timestamps_from_csv, shift_timestamps_to_start_from_zero


class ScherrerOphysSegmentationInterface(ExtractSegmentationInterface):
    """
    Data interface for the EXTRACT output of the Fee lab.

    The configuration parameters of EXTRACT are stored in the EXTRACTSegmentation container.
    """

    def __init__(
        self,
        file_path: str | Path,
        timestamps_file_path: str | Path,
        output_struct_name: str = "exOut",
        metadata_key: str = "scherrer_ophys",
    ):
        # The sampling frequency is replaced by the acquisition times from the CSV file below.
        super().__init__(
            file_path=file_path,
            sampling_frequency=30.0,
            output_struct_name=output_struct_name,
            metadata_key=metadata_key,
        )

        timestamps = get_timestamps_from_csv(file_path=timestamps_file_path)
        timestamps = shift_timestamps_to_start_from_zero(timestamps=timestamps)
        num_samples = self.segmentation_extractor.get_num_samples()
        assert (
            len(timestamps) == num_samples
        ), f"The number of timestamps ({len(timestamps)}) does not match the number of samples ({num_samples})."
        self.segmentation_extractor.set_times(times=timestamps)

    def add_image_segmentation(self, nwbfile: NWBFile) -> None:
        """
        Add the EXTRACTSegmentation container, which holds the configuration parameters
        of EXTRACT, to the NWB file. The plane segmentation is added to this container.
        """
        ophys = get_module(nwbfile, "ophys", "contains optical physiology processed data")
        image_segmentation = EXTRACTSegmentation(name="ImageSegmentation", **self.get_extract_segmentation_kwargs())
        ophys.add(image_segmentation)

    def get_extract_segmentation_kwargs(self) -> dict:
        """
        Returns the configuration parameters from the segmentation extractor in the format
        specified by the EXTRACTSegmentation class.
        """
        config = self.segmentation_extractor.config
        extract_segmentation_kwargs = dict()

        docval_args = EXTRACTSegmentation.__init__.__docval__["args"]
        for docval_arg in docval_args:
            if docval_arg["name"] not in config:
                continue
            config_name = docval_arg["name"]
            config_value = config[config_name]
            if isinstance(config_value, np.ndarray):
                if len(config_value) > 1 and not np.any(config_value):
                    # Skipping writing empty datasets
                    continue
                if len(config_value) == 1:
                    config_value = config_value[0]
            if docval_arg["type"] == bool:
                config_value = bool(config_value)

            if not isinstance(config_value, docval_arg["type"]):
                raise ValueError(
                    f"The data type {type(config_value)} for '{config_name}' does not match "
                    f"the expected {docval_arg['type']} type."
                    f"If this is intended, please open an issue at https://github.com/catalystneuro/ndx-extract/issues."
                )
            extract_segmentation_kwargs[config_name] = config_value

        return extract_segmentation_kwargs

    def add_to_nwbfile(self, nwbfile: NWBFile, metadata: dict | None = None, **conversion_options):
        self.add_image_segmentation(nwbfile=nwbfile)
        super().add_to_nwbfile(nwbfile=nwbfile, metadata=metadata, **conversion_options)
