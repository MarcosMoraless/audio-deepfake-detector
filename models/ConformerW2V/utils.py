import numpy as np
import torch
import torch.nn as nn
from conformer import ConformerBlock
from torch.nn.modules.transformer import _get_clones


def pad(x, max_len=64600):
    x_len = x.shape[0]
    if x_len >= max_len:
        return x[:max_len]
    # need to pad
    num_repeats = int(max_len / x_len) + 1
    padded_x = np.tile(x, (1, num_repeats))[:, :max_len][0]
    return padded_x


class MyConformer(nn.Module):
    def __init__(self, emb_size=128, heads=4, ffmult=4, exp_fac=2, kernel_size=16, n_encoders=1):
        super(MyConformer, self).__init__()
        self.dim_head = int(emb_size / heads)
        self.dim = emb_size
        self.heads = heads
        self.kernel_size = kernel_size
        self.n_encoders = n_encoders
        # Añadimos los encoders
        self.encoder_blocks = _get_clones(
            ConformerBlock(
                dim=emb_size,
                dim_head=self.dim_head,
                heads=heads,
                ff_mult=ffmult,
                conv_expansion_factor=exp_fac,
                conv_kernel_size=kernel_size,
            ),
            n_encoders,
        )
        # El token de classificación
        self.class_token = nn.Parameter(torch.rand(1, emb_size))
        self.fc5 = nn.Linear(emb_size, 2)

    def forward(self, x, device):  # x shape [bs, tiempo, frecuencia]
        # Añadimos el token de classificación a cada audio del batch
        x = torch.stack(
            [torch.vstack((self.class_token, x[i])) for i in range(len(x))]
        )  # [bs,1+tiempo,emb_size]
        # pasamos por los encoders:
        for layer in self.encoder_blocks:
            x = layer(x)  # [bs,1+tiempo,emb_size]
        # Consideramos solo la salida del token de classificación
        embedding = x[:, 0, :]  # [bs, emb_size] 1 embedding por audio en el batch
        out = self.fc5(embedding)  # [bs,2]
        return out, embedding
