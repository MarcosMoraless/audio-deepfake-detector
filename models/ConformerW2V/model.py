from .utils import MyConformer
import torch.nn as nn
import torchaudio
import torch


class ConformerW2V(nn.Module):
    def __init__(self, opt):
        super().__init__()
        self.opt = opt
        # Back-End
        ## wav2vec 2.0 network
        bundle = torchaudio.pipelines.WAV2VEC2_XLSR_300M
        self.W2V = bundle.get_model(dl_kwargs={"model_dir": "./models"})
        ### Como usamos el W2V, última capa, media de todas las capas o media pesada de todas las capas
        self.W2V_comb_tech = opt.W2V_comb_tech
        if self.W2V_comb_tech == "weighted":
            self.weights = nn.Parameter(torch.ones(24) / 24)
        ### Congelar el W2V: no actulizará sus pesos
        if opt.frozen:
            for param in self.W2V.parameters():
                param.requires_grad = False

        ## Linear layer: reduce la dim de la sec de vectores a la utilizada en el conformer
        self.LL = nn.Linear(1024, opt.embSize)
        self.first_bn = nn.BatchNorm2d(num_features=1)
        self.selu = nn.SELU(inplace=True)

        # Front-End: Conformer
        self.conformer = MyConformer(
            emb_size=opt.embSize,
            n_encoders=opt.NEncoders,
            heads=opt.heads,
            kernel_size=opt.krSize,
        )

    def forward(self, x, device):
        x_ssl_feat = self.SSL_features(x.squeeze(-1))
        output, embeddings = self.cal_emb_scores(x_ssl_feat, device)
        return output, embeddings

    def cal_emb_scores(self, x_ssl_feat, device):
        x = self.LL(x_ssl_feat)
        x = x.unsqueeze(dim=1)  # add channel #(bs, 1, frame_number, 144)
        x = self.first_bn(x)
        x = self.selu(x)
        x = x.squeeze(dim=1)
        out, emb = self.conformer(x, device)
        return out, emb

    def SSL_features(self, x):
        if self.W2V_comb_tech == "forward":
            x_ssl_feat, _ = self.W2V.forward(x)
            return x_ssl_feat
        elif self.W2V_comb_tech == "average":
            l, _ = self.W2V.extract_features(x)
            stack = torch.stack(l, dim=0)
            average = torch.mean(stack, dim=0)
            return average
        elif self.W2V_comb_tech == "weighted":
            l, _ = self.W2V.extract_features(x)
            stack = torch.stack(l, dim=0)
            weighted_tensors = stack * self.weights.view(24, 1, 1, 1)
            weighted_tensor = torch.sum(weighted_tensors, dim=0)
            return weighted_tensor
        else:
            raise Exception(
                "Tecnica de combinación no valida. \n La técnica que combina los embedings debe ser una de:\n - forward: no hay combinación\n - average: media de las capas transformer\n -weighted: media con pesos entrenables"
            )
