import torch
import torch.nn as nn
import torch.nn.functional as F


class Model(nn.Module):

    def __init__(self, model_config, hidden_size, num_layers):

        super().__init__()

        self.layer_norm = nn.LayerNorm(hidden_size, elementwise_affine=False)
        self.feature_weight = nn.Parameter(torch.zeros(num_layers))

        self.output_size = hidden_size


    def forward(self, x, attention_mask=None):

        x = self.layer_norm(x)
        norm_weights = F.softmax(self.feature_weight, dim=-1).unsqueeze(-1).unsqueeze(-1).unsqueeze(-1)
        x = (norm_weights * x).sum(dim=0)

        return x
