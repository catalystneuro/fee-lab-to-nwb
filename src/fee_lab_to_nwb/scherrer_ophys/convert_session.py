"""Primary script to run to convert an entire session of data using the NWBConverter."""

from pathlib import Path
from zoneinfo import ZoneInfo

from natsort import natsorted
from neuroconv.utils import dict_deep_update, load_dict_from_file

from fee_lab_to_nwb.scherrer_ophys import ScherrerOphysNWBConverter
from fee_lab_to_nwb.scherrer_ophys.utils import get_timestamps_from_csv, shift_timestamps_to_start_from_zero


def session_to_nwb(
    ophys_folder_path: str | Path,
    nwbfile_path: str | Path,
    ophys_dataset_timestamp: str = "2021-07-26T13_50_50",
    stub_test: bool = False,
    overwrite: bool = False,
):
    """
    Convert a session of Kiloscope imaging data to NWB.

    Parameters
    ----------
    ophys_folder_path : str or Path
        The folder that contains the imaging (invivo_*.avi) files, the behavior video (home_arena_*.avi),
        the acquisition times (.csv) and the EXTRACT output (extract_output.mat).
    nwbfile_path : str or Path
        The path of the NWB file. The behavior video is linked as an external file,
        so the NWB file should be written next to the behavior video.
    ophys_dataset_timestamp : str
        The timestamp of the recording in the file names.
    stub_test : bool
        When True, only the first samples of the imaging and segmentation data are written.
    overwrite : bool
        Whether to overwrite an existing NWB file.
    """
    ophys_folder_path = Path(ophys_folder_path)

    # The behavior video and the acquisition times of its frames
    behavior_video_file_path = ophys_folder_path / f"home_arena_{ophys_dataset_timestamp}.avi"
    behavior_data_file_path = ophys_folder_path / f"home_pos-speed-in_{ophys_dataset_timestamp}.csv"

    # The imaging (.avi) files in incremental order and the acquisition times of their frames
    ophys_file_paths = natsorted(ophys_folder_path.glob("invivo_*.avi"))
    ophys_timestamp_file_path = ophys_folder_path / f"invivo_{ophys_dataset_timestamp}.csv"
    # The EXTRACT output
    segmentation_data_file_path = ophys_folder_path / "extract_output.mat"

    source_data = dict(
        Video=dict(file_paths=[behavior_video_file_path], metadata_key="behavior_video"),
        Ophys=dict(ophys_file_paths=ophys_file_paths, timestamps_file_path=ophys_timestamp_file_path),
        Segmentation=dict(file_path=segmentation_data_file_path, timestamps_file_path=ophys_timestamp_file_path),
    )
    converter = ScherrerOphysNWBConverter(source_data=source_data)

    # The times of the imaging frames do not have timezone information,
    # the timezone of the behavior video times is used.
    ophys_times = get_timestamps_from_csv(file_path=ophys_timestamp_file_path)
    behavior_times = get_timestamps_from_csv(file_path=behavior_data_file_path)
    tzinfo = behavior_times[0].tz if behavior_times[0].tz is not None else ZoneInfo("US/Eastern")
    # The first imaging frame is the start of the session, the behavior video times are relative to it.
    session_start_time = ophys_times[0].replace(tzinfo=tzinfo)
    offset_in_seconds = (behavior_times[0] - session_start_time).total_seconds()
    behavior_timestamps = shift_timestamps_to_start_from_zero(timestamps=behavior_times) + offset_in_seconds
    converter.data_interface_objects["Video"].set_aligned_timestamps(aligned_timestamps=[behavior_timestamps])

    metadata = converter.get_metadata()
    metadata_from_yaml = load_dict_from_file(Path(__file__).parent / "metadata.yml")
    metadata = dict_deep_update(metadata, metadata_from_yaml)
    metadata["NWBFile"].update(
        session_start_time=session_start_time.to_pydatetime(),
        session_id=ophys_dataset_timestamp.replace("_", "-"),
    )

    conversion_options = dict(
        Ophys=dict(stub_test=stub_test),
        Segmentation=dict(stub_test=stub_test),
    )
    converter.run_conversion(
        nwbfile_path=nwbfile_path,
        metadata=metadata,
        conversion_options=conversion_options,
        overwrite=overwrite,
    )


if __name__ == "__main__":
    # The folder that contains the source data
    ophys_folder_path = Path("/Volumes/T9/data/fee-lab-to-nwb/ophys")
    ophys_dataset_timestamp = "2021-07-26T13_50_50"
    # The behavior video is linked from the NWB file, the NWB file is written next to it.
    nwbfile_path = ophys_folder_path / f"ophys_{ophys_dataset_timestamp}.nwb"

    session_to_nwb(
        ophys_folder_path=ophys_folder_path,
        nwbfile_path=nwbfile_path,
        ophys_dataset_timestamp=ophys_dataset_timestamp,
        stub_test=False,
        overwrite=True,
    )
