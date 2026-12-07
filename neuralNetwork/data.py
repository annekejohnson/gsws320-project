
import datasets
import pandas as pd

from sklearn.model_selection import train_test_split
from sklearn.feature_extraction.text import TfidfVectorizer


def prepare_data():

    
    # load dataset
    dataset = datasets.load_dataset(
        "ucberkeley-dlab/measuring-hate-speech"
    )
    
    df = pd.DataFrame(dataset["train"])

    df = df[df["target_gender"]].copy()

    df = df[["text", "hate_speech_score"]]

    df = df.groupby("text", as_index=False).agg({
        "hate_speech_score": "mean"
    })

    df = df[
        (df["hate_speech_score"] > 0.5) |
        (df["hate_speech_score"] < -1)
    ].copy()


    df["label"] = (
        df["hate_speech_score"] > 0.5
    ).astype(int)

    X = df["text"]
    y = df["label"]

    # split data in the same way every time
    X_train, X_temp, y_train, y_temp = train_test_split(
        X,
        y,
        test_size=0.3,
        random_state=42,
        stratify=y
    )

    X_val, X_test, y_val, y_test = train_test_split(
        X_temp,
        y_temp,
        test_size=0.5,
        random_state=42,
        stratify=y_temp
    )

    vectorizer = TfidfVectorizer(
        max_features=10000,
        lowercase=True
    )

    X_train = vectorizer.fit_transform(X_train)
    X_val = vectorizer.transform(X_val)
    X_test = vectorizer.transform(X_test)

    return X_train, X_val, X_test, y_train, y_val, y_test
