"""
LangChain tools for Titanic dataset analysis.

`make_titanic_tools(df, chart_store)` is a factory that returns a list of
LangChain tools closed over the DataFrame.  Each tool writes the latest
Plotly figure JSON into `chart_store["chart"]` so the FastAPI layer can
return it alongside the agent's text response.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from langchain.tools import tool


def make_titanic_tools(df: pd.DataFrame, chart_store: dict) -> list:
    # ------------------------------------------------------------------
    # 1. Gender distribution
    # ------------------------------------------------------------------
    @tool
    def analyze_gender() -> str:
        """
        Get the gender distribution of Titanic passengers (male vs female
        counts and percentages). Use when asked about male/female percentages,
        how many men or women were on board, or gender breakdown.
        """
        counts = df["Sex"].value_counts()
        total = len(df)
        male = int(counts.get("male", 0))
        female = int(counts.get("female", 0))

        fig = px.pie(
            values=[male, female],
            names=["Male", "Female"],
            title="Gender Distribution of Titanic Passengers",
            color_discrete_sequence=["#2196F3", "#E91E63"],
            hole=0.35,
        )
        fig.update_traces(textinfo="percent+label+value")
        chart_store["chart"] = fig.to_json()

        return (
            f"{male / total * 100:.1f}% of passengers were male ({male}) "
            f"and {female / total * 100:.1f}% were female ({female}) "
            f"out of {total} total passengers."
        )

    # ------------------------------------------------------------------
    # 2. Age distribution / histogram
    # ------------------------------------------------------------------
    @tool
    def analyze_age() -> str:
        """
        Show a histogram of passenger ages and return key age statistics
        (average, median, youngest, oldest). Use when asked about age
        distribution, average age, or an age histogram.
        """
        ages = df["Age"].dropna()

        fig = px.histogram(
            df.dropna(subset=["Age"]),
            x="Age",
            nbins=20,
            title="Age Distribution of Titanic Passengers",
            labels={"Age": "Age (years)", "count": "Passengers"},
            color_discrete_sequence=["#4CAF50"],
        )
        fig.update_layout(bargap=0.08, yaxis_title="Count")
        chart_store["chart"] = fig.to_json()

        return (
            f"Average age: {ages.mean():.1f} yrs, median: {ages.median():.1f} yrs. "
            f"Youngest: {ages.min():.0f} yrs; oldest: {ages.max():.0f} yrs. "
            f"Age data available for {len(ages)} of {len(df)} passengers."
        )

    # ------------------------------------------------------------------
    # 3. Ticket fares
    # ------------------------------------------------------------------
    @tool
    def analyze_fares() -> str:
        """
        Analyse ticket fare statistics — overall average and breakdown by
        passenger class. Use when asked about average/mean/min/max fare,
        ticket price, or cost by class.
        """
        avg = df["Fare"].mean()
        mn = df["Fare"].min()
        mx = df["Fare"].max()

        by_class = (
            df.groupby("Pclass")["Fare"]
            .mean()
            .reset_index()
            .rename(columns={"Fare": "Avg Fare (£)"})
        )
        by_class["Class"] = by_class["Pclass"].map(
            {1: "1st Class", 2: "2nd Class", 3: "3rd Class"}
        )

        fig = px.bar(
            by_class,
            x="Class",
            y="Avg Fare (£)",
            title="Average Ticket Fare by Passenger Class",
            color="Class",
            color_discrete_sequence=["#FFD700", "#A8A8A8", "#CD7F32"],
            text="Avg Fare (£)",
        )
        fig.update_traces(texttemplate="£%{text:.2f}", textposition="outside")
        fig.update_layout(showlegend=False)
        chart_store["chart"] = fig.to_json()

        c = by_class.set_index("Pclass")["Avg Fare (£)"]
        return (
            f"Average fare: £{avg:.2f} (range £{mn:.2f}–£{mx:.2f}). "
            f"By class — 1st: £{c.get(1, 0):.2f}, "
            f"2nd: £{c.get(2, 0):.2f}, 3rd: £{c.get(3, 0):.2f}."
        )

    # ------------------------------------------------------------------
    # 4. Embarkation ports
    # ------------------------------------------------------------------
    @tool
    def analyze_embarkation() -> str:
        """
        Show how many passengers boarded from each port: Southampton (S),
        Cherbourg (C), Queenstown (Q). Use when asked about embarkation,
        boarding ports, or where passengers got on the ship.
        """
        port_map = {"S": "Southampton", "C": "Cherbourg", "Q": "Queenstown"}
        counts = df["Embarked"].value_counts()
        total = counts.sum()

        data = pd.DataFrame(
            {
                "Port": [port_map.get(k, k) for k in counts.index],
                "Passengers": counts.values,
            }
        )

        fig = px.bar(
            data,
            x="Port",
            y="Passengers",
            title="Passengers by Embarkation Port",
            color="Port",
            color_discrete_sequence=["#3F51B5", "#FF5722", "#009688"],
            text="Passengers",
        )
        fig.update_traces(textposition="outside")
        fig.update_layout(showlegend=False)
        chart_store["chart"] = fig.to_json()

        parts = []
        for code, name in port_map.items():
            n = int(counts.get(code, 0))
            parts.append(f"{name}: {n} ({n / total * 100:.1f}%)")
        return "Embarkation — " + "; ".join(parts) + "."

    # ------------------------------------------------------------------
    # 5. Survival rates
    # ------------------------------------------------------------------
    @tool
    def analyze_survival() -> str:
        """
        Analyse survival rates overall, by passenger class, and by gender.
        Use when asked who survived, survival rates, how many died, or
        anything about who made it off the ship.
        """
        total = len(df)
        survived = int(df["Survived"].sum())

        by_class = df.groupby("Pclass")["Survived"].agg(["sum", "count"]).reset_index()
        by_class["Rate (%)"] = (by_class["sum"] / by_class["count"] * 100).round(1)
        by_class["Class"] = by_class["Pclass"].map(
            {1: "1st Class", 2: "2nd Class", 3: "3rd Class"}
        )

        by_gender = df.groupby("Sex")["Survived"].agg(["sum", "count"]).reset_index()
        by_gender["Rate (%)"] = (by_gender["sum"] / by_gender["count"] * 100).round(1)

        fig = px.bar(
            by_class,
            x="Class",
            y="Rate (%)",
            title="Survival Rate by Passenger Class",
            color="Class",
            color_discrete_sequence=["#FFD700", "#A8A8A8", "#CD7F32"],
            text="Rate (%)",
        )
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig.update_layout(yaxis_title="Survival Rate (%)", showlegend=False, yaxis_range=[0, 100])
        chart_store["chart"] = fig.to_json()

        rc = by_class.set_index("Pclass")["Rate (%)"]
        female_r = float(by_gender.loc[by_gender["Sex"] == "female", "Rate (%)"].iat[0])
        male_r = float(by_gender.loc[by_gender["Sex"] == "male", "Rate (%)"].iat[0])

        return (
            f"Overall survival rate: {survived / total * 100:.1f}% "
            f"({survived} survived, {total - survived} perished). "
            f"By class — 1st: {rc.get(1, 0)}%, 2nd: {rc.get(2, 0)}%, 3rd: {rc.get(3, 0)}%. "
            f"By gender — Female: {female_r}%, Male: {male_r}%."
        )

    # ------------------------------------------------------------------
    # 6. Passenger class distribution
    # ------------------------------------------------------------------
    @tool
    def analyze_passenger_class() -> str:
        """
        Show the distribution of 1st, 2nd, and 3rd class passengers.
        Use when asked about class breakdown, Pclass, or passenger class counts.
        """
        counts = df["Pclass"].value_counts().sort_index()
        total = len(df)
        c1, c2, c3 = int(counts.get(1, 0)), int(counts.get(2, 0)), int(counts.get(3, 0))

        fig = px.pie(
            values=[c1, c2, c3],
            names=["1st Class", "2nd Class", "3rd Class"],
            title="Passenger Class Distribution",
            color_discrete_sequence=["#FFD700", "#A8A8A8", "#CD7F32"],
            hole=0.35,
        )
        fig.update_traces(textinfo="percent+label+value")
        chart_store["chart"] = fig.to_json()

        return (
            f"Class distribution — 1st: {c1} ({c1/total*100:.1f}%), "
            f"2nd: {c2} ({c2/total*100:.1f}%), 3rd: {c3} ({c3/total*100:.1f}%). "
            f"Total: {total} passengers."
        )

    # ------------------------------------------------------------------
    # 7. General overview / summary
    # ------------------------------------------------------------------
    @tool
    def get_dataset_overview() -> str:
        """
        Return a general summary of the entire Titanic dataset including
        survival, gender, age, fares, and class. Use when asked for an
        overview, summary, or 'tell me about the dataset'.
        """
        total = len(df)
        survived = int(df["Survived"].sum())
        male = int((df["Sex"] == "male").sum())

        surv = [int(df[df["Pclass"] == c]["Survived"].sum()) for c in [1, 2, 3]]
        tot_c = [int((df["Pclass"] == c).sum()) for c in [1, 2, 3]]

        fig = go.Figure(
            data=[
                go.Bar(
                    name="Survived",
                    x=["1st Class", "2nd Class", "3rd Class"],
                    y=surv,
                    marker_color="#4CAF50",
                    text=surv,
                    textposition="auto",
                ),
                go.Bar(
                    name="Did Not Survive",
                    x=["1st Class", "2nd Class", "3rd Class"],
                    y=[tot_c[i] - surv[i] for i in range(3)],
                    marker_color="#F44336",
                    text=[tot_c[i] - surv[i] for i in range(3)],
                    textposition="auto",
                ),
            ]
        )
        fig.update_layout(
            barmode="stack",
            title="Survival by Passenger Class",
            xaxis_title="Class",
            yaxis_title="Passengers",
        )
        chart_store["chart"] = fig.to_json()

        return (
            f"Titanic dataset: {total} passengers. "
            f"Survival rate {survived/total*100:.1f}% ({survived} survived, {total-survived} perished). "
            f"Gender: {male/total*100:.1f}% male, {(total-male)/total*100:.1f}% female. "
            f"Avg age: {df['Age'].mean():.1f} yrs. Avg fare: £{df['Fare'].mean():.2f}. "
            f"Classes: 1st={tot_c[0]}, 2nd={tot_c[1]}, 3rd={tot_c[2]}."
        )

    # ------------------------------------------------------------------
    # 8. Survival by gender (dedicated)
    # ------------------------------------------------------------------
    @tool
    def analyze_survival_by_gender() -> str:
        """
        Compare survival rates between male and female passengers.
        Use when asked about gender and survival, women vs men, or
        'women and children first'.
        """
        g = df.groupby("Sex")["Survived"].agg(["sum", "count"]).reset_index()
        g["Died"] = g["count"] - g["sum"]
        g["Rate (%)"] = (g["sum"] / g["count"] * 100).round(1)
        g["Gender"] = g["Sex"].str.capitalize()

        fig = px.bar(
            g,
            x="Gender",
            y=["sum", "Died"],
            title="Survival by Gender",
            labels={"value": "Passengers", "variable": "Outcome"},
            barmode="group",
            color_discrete_map={"sum": "#4CAF50", "Died": "#F44336"},
            text_auto=True,
        )
        fig.for_each_trace(lambda t: t.update(name="Survived" if t.name == "sum" else t.name))
        chart_store["chart"] = fig.to_json()

        f_row = g.loc[g["Sex"] == "female"].iloc[0]
        m_row = g.loc[g["Sex"] == "male"].iloc[0]

        return (
            f"Female survival rate: {f_row['Rate (%)']:.1f}% "
            f"({int(f_row['sum'])}/{int(f_row['count'])} survived). "
            f"Male survival rate: {m_row['Rate (%)']:.1f}% "
            f"({int(m_row['sum'])}/{int(m_row['count'])} survived). "
            f"The 'women and children first' protocol is clearly visible in this data."
        )

    return [
        analyze_gender,
        analyze_age,
        analyze_fares,
        analyze_embarkation,
        analyze_survival,
        analyze_passenger_class,
        get_dataset_overview,
        analyze_survival_by_gender,
    ]
