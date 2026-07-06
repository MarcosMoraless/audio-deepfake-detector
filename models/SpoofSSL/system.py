import os
from importlib import import_module

import numpy as np
import librosa
import torch
import torch.nn as nn
from omegaconf import OmegaConf

from models.SpoofSSL.model import Model


class System(nn.Module):

    def __init__(self, dir_model, device):

        super().__init__()

        self.dir_model = dir_model
        self.device = device

        # Load configuration
        config_file = os.path.join(self.dir_model, 'config.yaml')
        self.config = OmegaConf.load(config_file)

        # Audio parameters
        self.min_length = int(self.config.model.audio.min_dur * self.config.model.audio.sampling_rate)

        # Load DNN model
        self.model = Model(self.config.model, self.dir_model)

        # Load ML calibrator
        calibrator_name = self.config.calibrator.name
        calibrator_cls = getattr(import_module('models.calibrator.{}'.format(calibrator_name)), 'Calibrator')
        self.calibrator = calibrator_cls(self.config.calibrator.params, self.dir_model)

        # Setup system
        self.setup()


    def setup(self):

        # Load model weights
        model_weights_path = os.path.join(self.dir_model, self.config.model.model_weights)
        model_ckpt = torch.load(model_weights_path, map_location=self.device, weights_only=True)
        self.model.load_state_dict(model_ckpt["state_dict"], strict=False)

        # Prepare model for evaluation in device
        self.to(self.device)
        self.eval()


    def forward(self, audio, lengths, feat_mask):

        output = self.model(audio, lengths, feat_mask)

        return output


    def predict(self, dict_input):

        # Preprocess audio
        speech = self.preprocess_audio(dict_input['audio'])

        # Prepare features
        audio, lengths, feat_mask = self.extract_features(speech)

        # Compute raw DNN score
        with torch.no_grad():
            output = self(audio, lengths, feat_mask)
            score = output[0].cpu().numpy()

        # Compute calibrated probability
        proba = self.calibrator.compute_proba(score)

        # Final result
        dict_output = {'calib_proba': proba, 'raw_score': score}

        return dict_output


    def extract_features(self, speech):

        audio, feat_mask = self.model.upstream.preprocess([speech], sr=self.config.model.audio.sampling_rate)
        lengths = torch.LongTensor([speech.shape[-1]])

        return audio.to(self.device), lengths.to(self.device), feat_mask.to(self.device)


    def preprocess_audio(self, speech):

        # Trimming
        if self.config.model.audio.apply_trim:
            speech = librosa.effects.trim(speech, top_db=self.config.model.audio.trim_db)[0]

        # Padding (minimum length)
        audio_length = speech.shape[-1]
        if audio_length < self.min_length:
            speech = np.pad(speech, (0,self.min_length-audio_length), 'wrap')

        return speech

