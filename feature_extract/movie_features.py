import pandas as pd
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from nltk.tokenize import sent_tokenize
import re
import spacy
from lexicalrichness import LexicalRichness

nlp = spacy.load('en_core_web_sm')

def text_sentiment(text: str, analyzer: SentimentIntensityAnalyzer) -> float:
    sentiment = 0

    scene = re.sub(r"[^a-zA-Z0-9.? ]+", '', text)
    scene_sentence = sent_tokenize(scene)
    for sentence in scene_sentence:
        sentiment += analyzer.polarity_scores(sentence)['compound']
    
    sentiment /= len(scene_sentence)
    return sentiment

def scene_sentiments(df: pd.DataFrame) -> pd.Series:
    analyzer = SentimentIntensityAnalyzer()
    # TODO: apply some sort of smoothing
    return df.Contents.apply(text_sentiment, analyzer = analyzer)

def scene_description_density(df: pd.DataFrame) -> float:
    action_word_count = df.Scene_action.str.count(' ').add(1).sum()
    dialogue_word_count = df.Scene_Dialogue.apply(lambda x: " ".join(x or [])).str.count(' ').add(1).sum()
    try:
        return action_word_count / dialogue_word_count
    except ZeroDivisionError:
        return None

def int_to_ext_ratio(df: pd.DataFrame) -> float:
    interior = df.Scene_Names.str.startswith('INT.').sum()
    exterior = df.Scene_Names.str.startswith('EXT.').sum()
    try:
        return interior / exterior
    except ZeroDivisionError:
        return None

def overall_lexical_richness(df: pd.DataFrame) -> float:
    combined = " ".join(df.Scene_Dialogue.apply(lambda x: " ".join(x or [])))
    return LexicalRichness(combined).mtld()

def extract_features_from_movie(df: pd.DataFrame) -> pd.Series:
    '''This is the main function that should return all the features extracted from the 
    movie script dataframe.
    
    Parameters:
    df: DataFrame read from a .pkl file in the /Films/ folder
    Returns:
    Series with all the extracted features'''
    features = pd.Series()

    sentiments = scene_sentiments(df)
    features['scene_sentiment_mean'] = sentiments.mean()
    features['scene_sentiment_std'] = sentiments.std()
    features['scene_sentiment_skew'] = sentiments.skew()

    features['scene_action_density'] = scene_description_density(df)

    features['int_to_ext_ratio'] = int_to_ext_ratio(df)

    features['scene_count'] = len(df)

    features['lexical_richness'] = overall_lexical_richness(df)

    #raise Exception("Unimplemented")

    return features