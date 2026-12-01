"""Primary NWBConverter class for this dataset."""

from neuroconv import NWBConverter
from neuroconv.datainterfaces import ExternalVideoInterface

from .scherrerophysimaginginterface import ScherrerOphysImagingInterface
from .scherrerophyssegmentationinterface import ScherrerOphysSegmentationInterface


class ScherrerOphysNWBConverter(NWBConverter):
    """Primary conversion class for the optical imaging data of the Fee lab."""

    data_interface_classes = dict(
        Video=ExternalVideoInterface,
        Ophys=ScherrerOphysImagingInterface,
        Segmentation=ScherrerOphysSegmentationInterface,
    )
