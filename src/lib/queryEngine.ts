import { titanicData, getStats, type Passenger } from "@/data/titanic";

export type ChartType = "bar" | "pie" | "histogram" | "none";

export interface QueryResult {
  text: string;
  chartType: ChartType;
  chartData: Array<Record<string, string | number>>;
  chartKeys?: { x: string; y: string; label?: string };
}

type QueryPattern = {
  patterns: RegExp[];
  handler: () => QueryResult;
};

const buildHistogram = (values: number[], binCount = 10, label = "Value"): { data: Array<Record<string, string | number>>; keys: { x: string; y: string } } => {
  const min = Math.min(...values);
  const max = Math.max(...values);
  const binSize = (max - min) / binCount;
  const bins: Record<string, number> = {};
  
  for (let i = 0; i < binCount; i++) {
    const low = Math.round(min + i * binSize);
    const high = Math.round(min + (i + 1) * binSize);
    const key = `${low}-${high}`;
    bins[key] = 0;
  }
  
  values.forEach(v => {
    const idx = Math.min(Math.floor((v - min) / binSize), binCount - 1);
    const low = Math.round(min + idx * binSize);
    const high = Math.round(min + (idx + 1) * binSize);
    bins[`${low}-${high}`]++;
  });
  
  return {
    data: Object.entries(bins).map(([range, count]) => ({ [label]: range, Count: count })),
    keys: { x: label, y: "Count" }
  };
};

const queryPatterns: QueryPattern[] = [
  // Male percentage
  {
    patterns: [/(?:percentage|percent|%|proportion|ratio).*(?:male|men|man)/i, /(?:male|men|man).*(?:percentage|percent|%|proportion)/i, /how many.*(?:male|men|man)/i],
    handler: () => {
      const stats = getStats();
      const data = [
        { Gender: "Male", Count: stats.males, Percentage: parseFloat(stats.malePercentage) },
        { Gender: "Female", Count: stats.females, Percentage: parseFloat(stats.femalePercentage) },
      ];
      return {
        text: `**${stats.malePercentage}%** of passengers were male (${stats.males} out of ${stats.total}). The remaining **${stats.femalePercentage}%** were female (${stats.females} passengers).`,
        chartType: "pie",
        chartData: data,
        chartKeys: { x: "Gender", y: "Count" }
      };
    }
  },
  // Female percentage
  {
    patterns: [/(?:percentage|percent|%|proportion|ratio).*(?:female|women|woman)/i, /(?:female|women|woman).*(?:percentage|percent|%|proportion)/i, /how many.*(?:female|women|woman)/i],
    handler: () => {
      const stats = getStats();
      const data = [
        { Gender: "Male", Count: stats.males, Percentage: parseFloat(stats.malePercentage) },
        { Gender: "Female", Count: stats.females, Percentage: parseFloat(stats.femalePercentage) },
      ];
      return {
        text: `**${stats.femalePercentage}%** of passengers were female (${stats.females} out of ${stats.total}). The remaining **${stats.malePercentage}%** were male.`,
        chartType: "pie",
        chartData: data,
        chartKeys: { x: "Gender", y: "Count" }
      };
    }
  },
  // Gender distribution (general)
  {
    patterns: [/gender\s*(distribution|breakdown|split)/i, /(?:male|female).*(?:and|vs|versus)/i],
    handler: () => {
      const stats = getStats();
      return {
        text: `The gender distribution was **${stats.malePercentage}% male** (${stats.males}) and **${stats.femalePercentage}% female** (${stats.females}) out of ${stats.total} total passengers.`,
        chartType: "pie",
        chartData: [
          { Gender: "Male", Count: stats.males },
          { Gender: "Female", Count: stats.females },
        ],
        chartKeys: { x: "Gender", y: "Count" }
      };
    }
  },
  // Age histogram
  {
    patterns: [/histogram.*age/i, /age.*histogram/i, /distribution.*age/i, /age.*distribution/i, /show.*age/i],
    handler: () => {
      const ages = titanicData.filter(p => p.Age !== null).map(p => p.Age as number);
      const { data, keys } = buildHistogram(ages, 12, "Age Range");
      const stats = getStats();
      return {
        text: `Here's the age distribution of Titanic passengers. The **average age was ${stats.avgAge}** years and the **median was ${stats.medianAge}** years. ${ages.length} passengers had age data available out of ${stats.total} total.`,
        chartType: "histogram",
        chartData: data,
        chartKeys: keys
      };
    }
  },
  // Average fare
  {
    patterns: [/average.*(?:fare|ticket|price|cost)/i, /(?:fare|ticket|price|cost).*average/i, /mean.*(?:fare|ticket|price)/i],
    handler: () => {
      const stats = getStats();
      const fareByClass = [1, 2, 3].map(c => {
        const passengers = titanicData.filter(p => p.Pclass === c);
        const avg = passengers.reduce((sum, p) => sum + p.Fare, 0) / passengers.length;
        return { Class: `Class ${c}`, "Average Fare": Math.round(avg * 100) / 100 };
      });
      return {
        text: `The **average ticket fare was £${stats.avgFare}**. Fares ranged from £${stats.minFare} to £${stats.maxFare}.\n\nBroken down by class:\n- **1st Class:** £${fareByClass[0]["Average Fare"]}\n- **2nd Class:** £${fareByClass[1]["Average Fare"]}\n- **3rd Class:** £${fareByClass[2]["Average Fare"]}`,
        chartType: "bar",
        chartData: fareByClass,
        chartKeys: { x: "Class", y: "Average Fare" }
      };
    }
  },
  // Fare distribution/histogram
  {
    patterns: [/(?:histogram|distribution).*fare/i, /fare.*(?:histogram|distribution)/i, /show.*fare/i],
    handler: () => {
      const fares = titanicData.map(p => p.Fare).filter(f => f < 200);
      const { data, keys } = buildHistogram(fares, 10, "Fare Range (£)");
      return {
        text: `Here's the fare distribution (excluding outliers above £200). Most passengers paid relatively modest fares, with a heavy concentration in the lower range typical of 3rd class tickets.`,
        chartType: "histogram",
        chartData: data,
        chartKeys: keys
      };
    }
  },
  // Embarkation port
  {
    patterns: [/embark/i, /(?:port|harbor|harbour)/i, /where.*board/i, /boarded.*from/i],
    handler: () => {
      const stats = getStats();
      const total = stats.embarkedS + stats.embarkedC + stats.embarkedQ;
      const data = [
        { Port: "Southampton (S)", Passengers: stats.embarkedS, Percentage: Math.round(stats.embarkedS / total * 100) },
        { Port: "Cherbourg (C)", Passengers: stats.embarkedC, Percentage: Math.round(stats.embarkedC / total * 100) },
        { Port: "Queenstown (Q)", Passengers: stats.embarkedQ, Percentage: Math.round(stats.embarkedQ / total * 100) },
      ];
      return {
        text: `Passengers embarked from three ports:\n- **Southampton (S):** ${stats.embarkedS} passengers (${data[0].Percentage}%)\n- **Cherbourg (C):** ${stats.embarkedC} passengers (${data[1].Percentage}%)\n- **Queenstown (Q):** ${stats.embarkedQ} passengers (${data[2].Percentage}%)\n\nSouthampton was by far the most common embarkation point.`,
        chartType: "bar",
        chartData: data,
        chartKeys: { x: "Port", y: "Passengers" }
      };
    }
  },
  // Survival rate
  {
    patterns: [/surviv/i, /(?:die|died|death|dead|perish)/i, /(?:who|how many).*(?:live|alive|made it)/i],
    handler: () => {
      const stats = getStats();
      const died = stats.total - stats.survived;
      const survByClass = [1, 2, 3].map(c => {
        const p = titanicData.filter(x => x.Pclass === c);
        const s = p.filter(x => x.Survived === 1).length;
        return { Class: `Class ${c}`, Survived: s, Died: p.length - s, "Rate (%)": Math.round(s / p.length * 100) };
      });
      return {
        text: `The overall survival rate was **${stats.survivalRate}%** — ${stats.survived} survived out of ${stats.total} passengers, while ${died} perished.\n\nSurvival by class:\n- **1st Class:** ${survByClass[0]["Rate (%)"]}%\n- **2nd Class:** ${survByClass[1]["Rate (%)"]}%\n- **3rd Class:** ${survByClass[2]["Rate (%)"]}%`,
        chartType: "bar",
        chartData: survByClass,
        chartKeys: { x: "Class", y: "Survived" }
      };
    }
  },
  // Passenger class
  {
    patterns: [/class.*distribution/i, /(?:how many|number).*class/i, /passenger.*class/i, /pclass/i, /1st.*2nd.*3rd/i, /class.*breakdown/i],
    handler: () => {
      const stats = getStats();
      const data = [
        { Class: "1st Class", Passengers: stats.class1, Percentage: Math.round(stats.class1 / stats.total * 100) },
        { Class: "2nd Class", Passengers: stats.class2, Percentage: Math.round(stats.class2 / stats.total * 100) },
        { Class: "3rd Class", Passengers: stats.class3, Percentage: Math.round(stats.class3 / stats.total * 100) },
      ];
      return {
        text: `Passenger class breakdown:\n- **1st Class:** ${stats.class1} passengers (${data[0].Percentage}%)\n- **2nd Class:** ${stats.class2} passengers (${data[1].Percentage}%)\n- **3rd Class:** ${stats.class3} passengers (${data[2].Percentage}%)\n\nThe majority of passengers traveled in 3rd class.`,
        chartType: "bar",
        chartData: data,
        chartKeys: { x: "Class", y: "Passengers" }
      };
    }
  },
  // Total passengers
  {
    patterns: [/(?:how many|total|number of).*passenger/i, /(?:total|count|size).*(?:dataset|data|record)/i],
    handler: () => {
      const stats = getStats();
      return {
        text: `The dataset contains **${stats.total} passengers**. Of these, ${stats.survived} survived and ${stats.total - stats.survived} perished.`,
        chartType: "pie",
        chartData: [
          { Status: "Survived", Count: stats.survived },
          { Status: "Perished", Count: stats.total - stats.survived },
        ],
        chartKeys: { x: "Status", y: "Count" }
      };
    }
  },
  // Average age
  {
    patterns: [/average.*age/i, /age.*average/i, /mean.*age/i, /(?:old|young).*passenger/i, /oldest/i, /youngest/i],
    handler: () => {
      const stats = getStats();
      const ages = titanicData.filter(p => p.Age !== null).map(p => p.Age as number);
      const oldest = titanicData.filter(p => p.Age !== null).sort((a, b) => (b.Age as number) - (a.Age as number))[0];
      const youngest = titanicData.filter(p => p.Age !== null).sort((a, b) => (a.Age as number) - (b.Age as number))[0];
      
      return {
        text: `The **average age was ${stats.avgAge}** years (median: ${stats.medianAge}).\n\n- **Oldest:** ${oldest.Name} at ${oldest.Age} years old\n- **Youngest:** ${youngest.Name} at ${youngest.Age} years old\n- Age data was available for ${ages.length} of ${stats.total} passengers.`,
        chartType: "none",
        chartData: [],
      };
    }
  },
  // Survival by gender
  {
    patterns: [/surviv.*(?:gender|male|female|men|women|sex)/i, /(?:gender|male|female|men|women).*surviv/i, /women.*children.*first/i],
    handler: () => {
      const males = titanicData.filter(p => p.Sex === "male");
      const females = titanicData.filter(p => p.Sex === "female");
      const maleSurv = males.filter(p => p.Survived === 1).length;
      const femaleSurv = females.filter(p => p.Survived === 1).length;
      
      const data = [
        { Gender: "Male", Survived: maleSurv, Died: males.length - maleSurv, "Rate (%)": Math.round(maleSurv / males.length * 100) },
        { Gender: "Female", Survived: femaleSurv, Died: females.length - femaleSurv, "Rate (%)": Math.round(femaleSurv / females.length * 100) },
      ];
      
      return {
        text: `Survival by gender shows a dramatic difference:\n- **Female survival rate:** ${data[1]["Rate (%)"]}% (${femaleSurv}/${females.length})\n- **Male survival rate:** ${data[0]["Rate (%)"]}% (${maleSurv}/${males.length})\n\nThis reflects the "women and children first" protocol followed during the evacuation.`,
        chartType: "bar",
        chartData: data,
        chartKeys: { x: "Gender", y: "Survived" }
      };
    }
  },
  // Family / SibSp / Parch
  {
    patterns: [/famil/i, /sibling/i, /spouse/i, /parent/i, /child/i, /sibsp/i, /parch/i, /alone|solo|traveling alone/i],
    handler: () => {
      const alone = titanicData.filter(p => p.SibSp === 0 && p.Parch === 0);
      const withFamily = titanicData.filter(p => p.SibSp > 0 || p.Parch > 0);
      const aloneSurv = alone.filter(p => p.Survived === 1).length;
      const famSurv = withFamily.filter(p => p.Survived === 1).length;
      
      return {
        text: `**${alone.length}** passengers traveled alone, while **${withFamily.length}** had family on board.\n\n- Solo travelers survival rate: **${Math.round(aloneSurv / alone.length * 100)}%**\n- Family travelers survival rate: **${Math.round(famSurv / withFamily.length * 100)}%**`,
        chartType: "bar",
        chartData: [
          { Group: "Alone", Survived: aloneSurv, Died: alone.length - aloneSurv },
          { Group: "With Family", Survived: famSurv, Died: withFamily.length - famSurv },
        ],
        chartKeys: { x: "Group", y: "Survived" }
      };
    }
  },
  // Cabin
  {
    patterns: [/cabin/i],
    handler: () => {
      const withCabin = titanicData.filter(p => p.Cabin !== null).length;
      const noCabin = titanicData.length - withCabin;
      return {
        text: `Only **${withCabin}** passengers (${Math.round(withCabin / titanicData.length * 100)}%) had cabin information recorded. **${noCabin}** passengers had no cabin data, likely indicating lower-class accommodation.`,
        chartType: "pie",
        chartData: [
          { Status: "Has Cabin", Count: withCabin },
          { Status: "No Cabin", Count: noCabin },
        ],
        chartKeys: { x: "Status", y: "Count" }
      };
    }
  },
  // Overview / general / summary
  {
    patterns: [/overview|summary|tell me about|describe|what.*dataset|general/i],
    handler: () => {
      const stats = getStats();
      return {
        text: `## Titanic Dataset Overview\n\nThe dataset contains **${stats.total}** passenger records.\n\n| Metric | Value |\n|--------|-------|\n| Survival Rate | ${stats.survivalRate}% |\n| Male/Female | ${stats.malePercentage}% / ${stats.femalePercentage}% |\n| Average Age | ${stats.avgAge} years |\n| Average Fare | £${stats.avgFare} |\n| 1st / 2nd / 3rd Class | ${stats.class1} / ${stats.class2} / ${stats.class3} |\n\nFeel free to ask specific questions about survival rates, demographics, fares, or any other aspect!`,
        chartType: "none",
        chartData: [],
      };
    }
  },
];

export function processQuery(query: string): QueryResult {
  for (const qp of queryPatterns) {
    for (const pattern of qp.patterns) {
      if (pattern.test(query)) {
        return qp.handler();
      }
    }
  }
  
  // Fallback
  return {
    text: `I can help you explore the Titanic dataset! Here are some things you can ask me:\n\n- 📊 **Demographics:** "What percentage of passengers were male?" or "Show me the age distribution"\n- 🚢 **Embarkation:** "How many passengers embarked from each port?"\n- 💰 **Fares:** "What was the average ticket fare?"\n- 🏥 **Survival:** "What was the survival rate?" or "Survival by gender"\n- 🎫 **Class:** "Show passenger class distribution"\n- 👨‍👩‍👧‍👦 **Family:** "How many traveled alone?"\n- 📋 **Overview:** "Give me a summary of the dataset"\n\nTry asking in natural language — I'll do my best to understand!`,
    chartType: "none",
    chartData: [],
  };
}
