import torch
from .utils import pad
import numpy as np

class collate:
    def __init__(self, opt):  # recibe los parametros de almacenamiento y los almacena
        self.opt = opt

    def test_input_fn(self, test_batch):
        list_wav = [
            item["raw_waveform"] for item in test_batch
        ]  # creamos una lista con los raw_waveform
        list_id = [item["file_id"] for item in test_batch]  # lista con los ids

        wav_pad = np.stack(
            [pad(item, 66800) for item in list_wav]
        )  # Uso un tamaño fijo de 66800 y stackeo
        wav_pad = torch.from_numpy(
            wav_pad
        ).float()  # transformo a torch, y como np usa float64 por defecto lo paso al float que uas torch
        output_batch = {
            "file_id": list_id,
            "features": wav_pad,
        }  # devuelvo un diccionario con mis features (los raw_waveform de tamaño fijo) y la lista de ids

        return output_batch


