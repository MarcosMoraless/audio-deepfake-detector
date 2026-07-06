from DA.RawBoost import add_arguments_RawBoost


def add_arguments(parser):
    add_arguments_RawBoost(parser)
    parser_model = parser.add_argument_group("Model")
    parser_model.add_argument(
        "--embSize", type=int, default=144, metavar="N", help="embedding size"
    )
    parser_model.add_argument(
        "--heads",
        type=int,
        default=4,
        metavar="N",
        help="heads of the conformer encoder",
    )
    parser_model.add_argument(
        "--krSize",
        type=int,
        default=31,
        metavar="N",
        help="kernel size conv module",
    )
    parser_model.add_argument(
        "--NEncoders",
        type=int,
        default=4,
        metavar="N",
        help="number of encoders of the conformer",
    )
    parser_model.add_argument(
        "--DA",
        type=int,
        default=5,
        help="Rawboost algos discriptions. 0: No augmentation 1: LnL_convolutive_noise, 2: ISD_additive_noise, 3: SSI_additive_noise, 4: series algo (1+2+3), \
                          5: series algo (1+2), 6: series algo (1+3), 7: series algo(2+3), 8: parallel algo(1,2) .[default=0]",
    )
    parser_model.add_argument(
        "--W2V_comb_tech",
        type=str,
        default="forward",
        choices=["forward", "average", "weighted"],
        help="Como usamos las salidas del W2V: última capa, media de todas las capas o media pesada de todas las capas",
    )
    parser_model.add_argument(
        "--frozen",
        default=False,
        type=lambda x: (str(x).lower() in ["true", "yes", "1"]),
        help="False: los parametros del W2V no se actualizarán, True: fine-tuning del W2V",
        )



