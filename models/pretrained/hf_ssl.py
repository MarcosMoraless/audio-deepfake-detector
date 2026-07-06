import os

import torch
import torch.nn as nn
from transformers import AutoFeatureExtractor, AutoModel


class Model(nn.Module):

    def __init__(self, model_config, model_dir):

        super().__init__()

        pretrained_path = os.path.join(model_dir, model_config.version)
        
        self.feat_extractor = AutoFeatureExtractor.from_pretrained(pretrained_path)
        self.model = AutoModel.from_pretrained(pretrained_path)

        self.hidden_size = self.model.config.hidden_size
        self.num_layers = self.model.config.num_hidden_layers + 1

        self.return_att_mask = self.feat_extractor.return_attention_mask


    def forward(self, audio, lengths, feat_mask):

        embeddings = self.model(input_values=audio, attention_mask=feat_mask, output_hidden_states=True)
        ssl_feats = torch.stack(embeddings.hidden_states, dim=0)

        feat_lengths = self.model._get_feat_extract_output_lengths(lengths)

        B = ssl_feats.shape[1]
        T = ssl_feats.shape[2]
        attention_mask = torch.zeros((B, T), dtype=ssl_feats.dtype, device=ssl_feats.device)

        attention_mask[(torch.arange(attention_mask.shape[0], device=attention_mask.device), feat_lengths - 1)] = 1
        attention_mask = attention_mask.flip([-1]).cumsum(-1).flip([-1])

        return ssl_feats, attention_mask
        

    def preprocess(self, list_wav, sr):

        features = self.feat_extractor(list_wav, sampling_rate=sr, padding=True, return_tensors='pt')
        audio_pad = features.input_values
        feat_mask = features.attention_mask if self.return_att_mask else None

        return audio_pad, feat_mask
