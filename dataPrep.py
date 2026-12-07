# data prep

# take dataset from online
# clean data (only use phrase and rating!)
# normalize ratings
# return 
import datasets
from sklearn.model_selection import train_test_split



def setup(): 
    dataset = datasets.load_dataset('ucberkeley-dlab/measuring-hate-speech')
    df = dataset['train'].to_pandas()

    genderdf = df[df["target_gender"]]

    mincolumns = genderdf[[
        "comment_id",
        "hate_speech_score",
        "text",
        "target_gender_non_binary",
        "target_gender_transgender_men",
        "target_gender_transgender_unspecified",
        "target_gender_transgender_women",
        "target_gender_other"
    ]]

    # keep only messages with a hate speech score above 0.5
    mincolumns = mincolumns[mincolumns["hate_speech_score"] > 0.5]

    # remove duplicate messages
    mincolumns = mincolumns.drop_duplicates(subset=["text"])
    #mincolumns = mincolumns.sample(frac=1/3, random_state=42)
    mincolumns.to_csv("output.csv", index=False)

    return mincolumns

def trainingData(df):

    X = df["text"]
    y = df["label"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42,
        stratify=y
    )

    return X_train, X_test, y_train, y_test

setup()