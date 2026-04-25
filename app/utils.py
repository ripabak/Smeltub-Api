from fastapi.responses import StreamingResponse
import joblib
import pandas as pd
import numpy as np
import os
from scipy import signal
import seaborn as sns
import matplotlib.pyplot as plt
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from io import BytesIO

# List of sensor columns
# sensor_columns = ['MQ2', 'MQ3', 'MQ4', 'MQ6', 'MQ7', 'MQ8', 'MQ135']
sensor_columns = ['MQ2', 'MQ3', 'MQ4', 'MQ6', 'MQ7']

model_filename = 'support_vector_machine_model.joblib'
# Load the model from the file
loaded_model = joblib.load(model_filename)
# Load PCA
pca = joblib.load('pca.joblib')

# Function to calculate correlation features
def calculate_pairwise_correlation(df: pd.DataFrame) -> list:
    # Calculate the pairwise correlation matrix
    correlation_matrix = df[sensor_columns].corr(method='kendall')
    
    # Convert to a feature vector
    correlation_features = []
    for i in range(len(sensor_columns)):
        for j in range(i+1, len(sensor_columns)):
            correlation_features.append(correlation_matrix.iloc[i, j])
    
    return correlation_features

# Function to calculate correlation features
def calculate_correlation_features(df: pd.DataFrame) -> list:
    # Ensure that the timestamp is treated as a numerical variable
    df['timestamp'] = pd.to_numeric(df['timestamp'])
    
    # Calculate the correlation of each sensor with timestamp
    corr_features = []
    for sensor in sensor_columns:
        corr = df['timestamp'].corr(df[sensor], method='pearson')
        corr_features.append(corr)
    
    return corr_features

# Function to calculate additional features using list
def calculate_additional_features(df):
    additional_features = []
    for col in sensor_columns:
        additional_features.append(df[col].mean())  # Append mean
        additional_features.append(df[col].std())   # Append standard deviation
        additional_features.append(df[col].min())   # Append minimum value
        additional_features.append(df[col].max())   # Append maximum value
        additional_features.append(df[col].max() - df[col].min())  # Append range (max - min)
    return additional_features

def predict_label_and_confidence(file_path, model = loaded_model):
    # Calculate correlation features for the new file
    df = pd.read_csv(file_path)
    df = df.iloc[0:30]

    # Preprocess new data
    scaler = StandardScaler()
    df_scaled = pd.DataFrame(scaler.fit_transform(df), columns=df.columns)

    # Calculate features
    corr_features = calculate_correlation_features(df_scaled)
    additional_features = calculate_additional_features(df_scaled)
    combined_features = corr_features + additional_features
    features = np.array([combined_features])
    
    # Apply PCA to new data
    new_data_pca = pca.transform(features)
    
    # Use the model to predict the label
    prediction = model.predict(new_data_pca)
    
    # Get the probabilities for the prediction
    probabilities = model.predict_proba(new_data_pca)
    
    # Confidence score for the predicted class
    predicted_class = prediction[0]
    confidence_score = round(probabilities[0][0], 2)
    
    # Map prediction to label
    label = 'TB' if predicted_class == 1 else 'NON TB'
    
    return label, confidence_score

# Function to handle outliers using Winsorizing
def handle_outliers_winsorize(df, sensor_columns=sensor_columns, lower_quantile=0.05, upper_quantile=0.9):
    df_clean = df.copy()
    for col in sensor_columns:
        lower_bound = df_clean[col].quantile(lower_quantile)
        upper_bound = df_clean[col].quantile(upper_quantile)
        df_clean[col] = np.where(df_clean[col] < lower_bound, lower_bound, df_clean[col])
        df_clean[col] = np.where(df_clean[col] > upper_bound, upper_bound, df_clean[col])
    return df_clean

def generate_plot_before_after(df, df_smoothed):
    # Set the style of the visualization
    sns.set(style="whitegrid")

    # Initialize the plot
    plt.figure(figsize=(14, 8))

    # Plot the original gas sensor data
    for sensor in sensor_columns:
        plt.plot(df['timestamp'], df[sensor], label=f'Before {sensor}', alpha=0.3)

    # Plot the smoothed gas sensor data
    for sensor in sensor_columns:
        plt.plot(df['timestamp'], df_smoothed[sensor], label=f'Smoothed {sensor}')

    # Add titles and labels
    plt.title('Gas Sensor Readings Over Time (Before and After Smoothing)')
    plt.xlabel('Time (seconds)')
    plt.ylabel('Gas Sensor Readings')
    plt.legend(loc='upper left')

    # Save the plot to a BytesIO buffer
    buf = BytesIO()
    plt.savefig(buf, format='png')
    buf.seek(0)

    # Close the plot to free memory
    plt.close()

    return buf

def show_gas_graf(file_path: str):
    # Load the data from the file
    df = pd.read_csv(file_path)

    # Convert the 'timestamp' column to seconds from the start
    df['timestamp'] = df['timestamp'] - df['timestamp'].iloc[0]

    # Handle outliers
    df_clean = handle_outliers_winsorize(df)

    df_smoothed = df_clean.copy()
    for sensor in sensor_columns:
        # Determine the appropriate window length for the Savitzky-Golay filter
        column_length = len(df_smoothed[sensor])
        window_length = min(11, column_length - (column_length % 2) - 1)  # Ensure window length is odd and <= column length

        if window_length < 3:
            # Skip filtering if there are not enough points
            df_smoothed[sensor] = df_smoothed[sensor]
        else:
            df_smoothed[sensor] = signal.savgol_filter(df_smoothed[sensor], window_length=window_length, polyorder=1)

    buf = generate_plot_before_after(df, df_smoothed)

    return StreamingResponse(buf, media_type="image/png")