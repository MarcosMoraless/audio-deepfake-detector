from importlib import import_module

import torch
import torch.nn as nn


class Model(nn.Module):

    def __init__(self, model_config, model_dir):

        super().__init__()

        # Upstream model
        model_name = model_config.upstream.name
        model_cls = getattr(import_module('models.pretrained.{}'.format(model_name)), 'Model')
        self.upstream = model_cls(model_config.upstream.params, model_dir)

        # Adapter
        model_name = model_config.adapter.name
        model_cls = getattr(import_module('models.adapter.{}'.format(model_name)), 'Model')
        self.adapter = model_cls(model_config.adapter.params, self.upstream.hidden_size, self.upstream.num_layers)

        # Embedding model
        model_name = model_config.emb_model.name
        model_cls = getattr(import_module('models.emb_model.{}'.format(model_name)), 'Model')
        self.emb_model = model_cls(model_config.emb_model.params, self.adapter.output_size)

        # Classifier
        num_classes = 1 if model_config.one_class else 2

        model_name = model_config.classifier.name
        model_cls = getattr(import_module('models.classifier.{}'.format(model_name)), 'Model')
        self.classifier = model_cls(model_config.classifier.params, self.emb_model.emb_size, num_classes)


    def forward(self, audio, lengths, feat_mask):

        x, attention_mask = self.upstream(audio, lengths, feat_mask)

        x = self.adapter(x, attention_mask)
        x = self.emb_model(x, attention_mask)
        x = self.classifier(x)

        x = x.squeeze(-1)

        return x
