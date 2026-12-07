# outdated file 
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, accuracy_score
import neuralNetwork.data as data

X_train, X_val, X_test, y_train, y_val, y_test = data.prepare_data()
# create the classifier
model = LogisticRegression(max_iter=1000)

# train using the TF-IDF training data
model.fit(X_train, y_train)

# predict validation labels
predictions = model.predict(X_val)

# evaluate
print("Validation accuracy:", accuracy_score(y_val, predictions))

print(classification_report(
    y_val,
    predictions,
    target_names=["Inoffensive", "Offensive"]
))

print("Confusion Matrix:")
print(confusion_matrix(y_val, predictions))
