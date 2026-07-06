import torch
import torch.nn as nn
import torch.nn.functional as F


class Model(nn.Module):

    def __init__(self, model_config, input_size):

        super().__init__()

        self.emb_size = model_config.emb_size
        self.compute_std = model_config.compute_std

        # Frame-wise processing
        self.layer_nn_1 = nn.Linear(input_size, model_config.hidden_size)
        self.layer_nn_2 = nn.Linear(model_config.hidden_size, model_config.hidden_size)
        self.dropout_layer = nn.Dropout(p=model_config.dropout_rate)

        # Time pooling
        self.W_a = nn.Linear(model_config.hidden_size, model_config.hidden_size)
        self.W = nn.Linear(model_config.hidden_size, model_config.nheads)

        # Final layer
        asp_size = 2*model_config.hidden_size if self.compute_std else model_config.hidden_size
        self.linear_layer = nn.Linear(asp_size, model_config.emb_size)  


    def forward(self, x, attention_mask):

        x = self.layer_nn_1(x)
        x = F.relu(x)
        x = self.dropout_layer(x)
        x = self.layer_nn_2(x)

        att_logits = self.W(F.relu(self.W_a(x))).squeeze(-1)
        att_logits = torch.logsumexp(att_logits, dim=-1)
        att_logits = att_logits + attention_mask.log()
        att_w = F.softmax(att_logits, dim=-1).unsqueeze(-1)
        x_mean = torch.sum(x * att_w, dim=1)

        if self.compute_std:
            x_std = torch.sqrt(torch.sum(torch.square(x) * att_w, dim=1) - torch.square(x_mean) + 1e-12)
            x = torch.cat((x_mean, x_std), dim=-1)
        else:
            x = x_mean

        x = self.linear_layer(x)

        return x
