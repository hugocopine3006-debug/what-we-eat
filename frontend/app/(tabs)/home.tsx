import React, { useEffect } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  ScrollView,
  Image,
} from 'react-native';
import { router } from 'expo-router';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useAuthStore } from '../../src/store/authStore';
import { useIngredientsStore } from '../../src/store/ingredientsStore';
import { Colors } from '../../src/constants/colors';
import { Ionicons } from '@expo/vector-icons';

export default function HomeScreen() {
  const { user, logout } = useAuthStore();
  const { ingredients, fetchIngredients } = useIngredientsStore();

  useEffect(() => {
    fetchIngredients();
  }, []);

  const firstName = user?.first_name || user?.name?.split(' ')[0] || 'Chef';

  return (
    <SafeAreaView style={styles.container} edges={['top']}>
      <ScrollView style={styles.scrollView} showsVerticalScrollIndicator={false}>
        {/* Header */}
        <View style={styles.header}>
          <View>
            <Text style={styles.greeting}>Hello, {firstName}</Text>
            <Text style={styles.subGreeting}>What shall we cook today?</Text>
          </View>
          <TouchableOpacity
            style={styles.profileButton}
            onPress={() => router.push('/(tabs)/profile')}
          >
            {user?.picture ? (
              <Image source={{ uri: user.picture }} style={styles.profileImage} />
            ) : (
              <Ionicons name="person-circle" size={44} color={Colors.primary} />
            )}
          </TouchableOpacity>
        </View>

        {/* Hero Card */}
        <View style={styles.heroCard}>
          <View style={styles.heroContent}>
            <View style={styles.fridgeIcon}>
              <Ionicons name="fast-food" size={50} color={Colors.primary} />
            </View>
            <Text style={styles.heroTitle}>What's in your fridge?</Text>
            <Text style={styles.heroSubtitle}>
              Add your ingredients and discover delicious recipes you can make right now!
            </Text>
            <TouchableOpacity
              style={styles.ctaButton}
              onPress={() => router.push('/ingredients')}
            >
              <Ionicons name="add-circle" size={24} color={Colors.white} />
              <Text style={styles.ctaButtonText}>Add Ingredients</Text>
            </TouchableOpacity>
          </View>
        </View>

        {/* Saved Ingredients */}
        {ingredients.length > 0 && (
          <View style={styles.ingredientsSection}>
            <View style={styles.sectionHeader}>
              <Text style={styles.sectionTitle}>Your Ingredients</Text>
              <TouchableOpacity onPress={() => router.push('/ingredients')}>
                <Text style={styles.editButton}>Edit</Text>
              </TouchableOpacity>
            </View>
            <View style={styles.ingredientsList}>
              {ingredients.slice(0, 8).map((ingredient, index) => (
                <View key={index} style={styles.ingredientChip}>
                  <Text style={styles.ingredientChipText}>{ingredient}</Text>
                </View>
              ))}
              {ingredients.length > 8 && (
                <View style={styles.moreChip}>
                  <Text style={styles.moreChipText}>+{ingredients.length - 8} more</Text>
                </View>
              )}
            </View>
            <TouchableOpacity
              style={styles.findRecipesButton}
              onPress={() => router.push('/ingredients')}
            >
              <Ionicons name="search" size={20} color={Colors.white} />
              <Text style={styles.findRecipesText}>Find Recipes</Text>
            </TouchableOpacity>
          </View>
        )}

        {/* Quick Tips */}
        <View style={styles.tipsSection}>
          <Text style={styles.sectionTitle}>Quick Tips</Text>
          <View style={styles.tipCard}>
            <Ionicons name="bulb" size={24} color={Colors.warning} />
            <View style={styles.tipContent}>
              <Text style={styles.tipTitle}>Add more ingredients</Text>
              <Text style={styles.tipText}>
                The more ingredients you add, the better recipe suggestions you'll get!
              </Text>
            </View>
          </View>
        </View>
      </ScrollView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: Colors.background,
  },
  scrollView: {
    flex: 1,
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 20,
    paddingTop: 16,
    paddingBottom: 24,
  },
  greeting: {
    fontSize: 28,
    fontWeight: 'bold',
    color: Colors.text,
  },
  subGreeting: {
    fontSize: 16,
    color: Colors.textSecondary,
    marginTop: 4,
  },
  profileButton: {
    width: 44,
    height: 44,
    borderRadius: 22,
    overflow: 'hidden',
  },
  profileImage: {
    width: 44,
    height: 44,
    borderRadius: 22,
  },
  heroCard: {
    marginHorizontal: 20,
    backgroundColor: Colors.secondary,
    borderRadius: 20,
    overflow: 'hidden',
  },
  heroContent: {
    padding: 24,
    alignItems: 'center',
  },
  fridgeIcon: {
    width: 80,
    height: 80,
    borderRadius: 40,
    backgroundColor: Colors.white,
    justifyContent: 'center',
    alignItems: 'center',
    marginBottom: 16,
  },
  heroTitle: {
    fontSize: 22,
    fontWeight: 'bold',
    color: Colors.text,
    marginBottom: 8,
  },
  heroSubtitle: {
    fontSize: 14,
    color: Colors.textSecondary,
    textAlign: 'center',
    marginBottom: 20,
    lineHeight: 20,
  },
  ctaButton: {
    flexDirection: 'row',
    alignItems: 'center',
    backgroundColor: Colors.primary,
    paddingVertical: 14,
    paddingHorizontal: 24,
    borderRadius: 12,
    gap: 8,
  },
  ctaButtonText: {
    color: Colors.white,
    fontSize: 16,
    fontWeight: '600',
  },
  ingredientsSection: {
    marginHorizontal: 20,
    marginTop: 24,
    backgroundColor: Colors.white,
    borderRadius: 16,
    padding: 16,
    shadowColor: Colors.black,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius: 8,
    elevation: 2,
  },
  sectionHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 12,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: Colors.text,
  },
  editButton: {
    fontSize: 14,
    color: Colors.primary,
    fontWeight: '500',
  },
  ingredientsList: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    gap: 8,
  },
  ingredientChip: {
    backgroundColor: Colors.secondary,
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 20,
  },
  ingredientChipText: {
    fontSize: 14,
    color: Colors.primary,
    fontWeight: '500',
    textTransform: 'capitalize',
  },
  moreChip: {
    backgroundColor: Colors.surface,
    paddingVertical: 6,
    paddingHorizontal: 12,
    borderRadius: 20,
  },
  moreChipText: {
    fontSize: 14,
    color: Colors.textSecondary,
  },
  findRecipesButton: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    backgroundColor: Colors.primary,
    paddingVertical: 12,
    borderRadius: 10,
    marginTop: 16,
    gap: 8,
  },
  findRecipesText: {
    color: Colors.white,
    fontSize: 16,
    fontWeight: '600',
  },
  tipsSection: {
    marginHorizontal: 20,
    marginTop: 24,
    marginBottom: 24,
  },
  tipCard: {
    flexDirection: 'row',
    backgroundColor: Colors.white,
    padding: 16,
    borderRadius: 12,
    marginTop: 12,
    gap: 12,
    alignItems: 'flex-start',
    shadowColor: Colors.black,
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.05,
    shadowRadius: 8,
    elevation: 2,
  },
  tipContent: {
    flex: 1,
  },
  tipTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: Colors.text,
    marginBottom: 4,
  },
  tipText: {
    fontSize: 14,
    color: Colors.textSecondary,
    lineHeight: 20,
  },
});
