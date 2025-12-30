import argparse
import logging
from pathlib import Path

from model.load_model import load_model
from scripts.load_data import load_data
from scripts.preprocess import preprocess
from scripts.score import generate_scores
from scripts.save_output import save_submission
from scripts.feature_importances import save_top_feature_importances
from scripts.plot_density import plot_score_density


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description='Fraud detection inference service')
    parser.add_argument('--input_path', type=str, default='/app/input/test.csv', help='Path to the input CSV file')
    parser.add_argument('--model_path', type=str, default='/app/model/model.pkl', help='Path to the trained model file')
    parser.add_argument('--output_path', type=str, default='/app/output/submission.csv', help='Path to save the submission CSV')
    parser.add_argument('--feature_importances_path', type=str, default='/app/output/feature_importances_top5.json', help='Path to save the top‑5 feature importances')
    parser.add_argument('--score_density_path', type=str, default='/app/output/scores_density.png', help='Path to save the score density plot')
    parser.add_argument('--disable_analytics', action='store_true', help='Skip computing feature importances and density plot')
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
    logging.info('Starting fraud detection pipeline')

    input_path = Path(args.input_path)
    model_path = Path(args.model_path)
    output_path = Path(args.output_path)

    logging.info('Loading data from %s', input_path)
    df_raw = load_data(input_path)
    logging.info('Loaded input with shape %s', df_raw.shape)

    sample_ids = df_raw['transaction_id'] if 'transaction_id' in df_raw.columns else df_raw.index

    df_features = preprocess(df_raw)
    logging.info('After preprocessing shape is %s', df_features.shape)

    logging.info('Loading model from %s', model_path)
    model = load_model(model_path)

    logging.info('Generating scores')
    scores = generate_scores(df_features, model)

    logging.info('Writing submission to %s', output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    save_submission(scores, sample_ids, output_path)

    if not args.disable_analytics:
        try:
            if hasattr(model, 'named_steps') and 'preprocessor' in model.named_steps:
                preproc = model.named_steps['preprocessor']
                if hasattr(preproc, 'get_feature_names_out'):
                    feature_names = preproc.get_feature_names_out()
                else:
                    feature_names = [f'feature_{i}' for i in range(model.named_steps['classifier'].coef_.shape[1])]
            else:
                feature_names = [f'feature_{i}' for i in range(model.named_steps['classifier'].coef_.shape[1])]
            logging.info('Saving top‑5 feature importances to %s', args.feature_importances_path)
            save_top_feature_importances(model, feature_names, args.feature_importances_path)
        except Exception as exc:
            logging.warning('Error computing feature importances: %s', exc)
        try:
            logging.info('Saving score density plot to %s', args.score_density_path)
            plot_score_density(scores, args.score_density_path)
        except Exception as exc:
            logging.warning('Error plotting score density: %s', exc)
    else:
        logging.info('Analytics generation disabled')

    logging.info('Pipeline finished successfully')


if __name__ == '__main__':
    main()
