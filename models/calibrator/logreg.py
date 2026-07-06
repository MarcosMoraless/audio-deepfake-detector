import os
import joblib


class Calibrator(object):

    def __init__(self, model_config, model_dir):

        # Load calibrator parameters
        calibrator_path = os.path.join(model_dir, model_config.model_path)
        self.model_lr = joblib.load(calibrator_path)

        # Choose the probability class (real or fake)
        self.proba_idx = 0 if model_config.fake_class else 1


    def compute_proba(self, score):

        proba = self.model_lr.predict_proba([[score]])[0,self.proba_idx]

        return proba