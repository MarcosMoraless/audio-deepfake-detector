import torch
import torch.nn as nn


class Model(nn.Module):

    def __init__(self, model_config, emb_size, num_classes):

        super().__init__()

        self.center = nn.Parameter(torch.randn(1, emb_size, num_classes))
        self.cosine_similarity = nn.CosineSimilarity(dim=1)


    def forward(self, x):

        x = self.cosine_similarity(self.center, x.unsqueeze(-1))

        return x